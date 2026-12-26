import {
  PaymentError,
  paymentEndpoints,
  isQuoteExpired,
  isQuoteDebitConsistent,
  type PaymentPort,
  type PaymentKind,
  type PaymentRequest,
  type PaymentQuote,
  type PaymentConfirmation,
  type PaymentAcceptance,
  type PaymentStatusResponse,
} from '../domain/payments'

import { isUuid } from './schema-validator'

import {
  validatePaymentSchema,
  validatePaymentResponse,
} from './payment-validator'

interface AccessTokenProvider {
  getAccessToken(): Promise<string>
}

type Operation = 'quote' | 'submit' | 'status'

const idempotencyPattern = /^[A-Za-z0-9._-]{16,128}$/
const correlationPattern = /^[A-Za-z0-9._-]{1,128}$/

function sameId(left: string, right: string): boolean {
  return left.toLowerCase() === right.toLowerCase()
}

export class PaymentClient implements PaymentPort {
  private readonly session: AccessTokenProvider

  constructor(session: AccessTokenProvider) {
    this.session = session
  }

  private async request<T>(
    kind: PaymentKind,
    operation: Operation,
    path: string,
    expectedStatus: number,
    body?: unknown,
    idempotencyKey?: string,
  ): Promise<{ payload: T; location: string | null }> {
    const submission = operation === 'submit'

    if (window.location.protocol !== 'https:') {
      throw new PaymentError(0, 'SECURE_TRANSPORT_REQUIRED')
    }

    let token: string

    try {
      token = await this.session.getAccessToken()
    } catch {
      throw new PaymentError(401, 'AUTHENTICATION_REQUIRED')
    }

    const correlationId = crypto.randomUUID()

    const headers: Record<string, string> = {
      Authorization: `Bearer ${token}`,
      Accept: 'application/json, application/problem+json',
      'X-Correlation-ID': correlationId,
    }

    if (body !== undefined) {
      headers['Content-Type'] = 'application/json'
    }

    if (idempotencyKey !== undefined) {
      headers['Idempotency-Key'] = idempotencyKey
    }

    let response: Response

    try {
      response = await fetch(path, {
        method: operation === 'status' ? 'GET' : 'POST',
        mode: 'same-origin',
        credentials: 'omit',
        cache: 'no-store',
        redirect: 'error',
        signal: AbortSignal.timeout(10000),
        headers,
        body: body === undefined
          ? undefined
          : JSON.stringify(body),
      })
    } catch {
      throw new PaymentError(
        0,
        submission ? 'OUTCOME_UNCERTAIN' : 'SERVICE_UNAVAILABLE',
        submission,
        correlationId,
      )
    }

    const responseCorrelation =
      response.headers.get('X-Correlation-ID')

    if (
      !responseCorrelation ||
      !correlationPattern.test(responseCorrelation) ||
      responseCorrelation !== correlationId ||
      response.headers.get('Cache-Control')?.trim().toLowerCase()
        !== 'no-store'
    ) {
      throw new PaymentError(
        502,
        'INVALID_RESPONSE',
        submission,
        correlationId,
      )
    }

    let payload: unknown

    try {
      payload = await response.json()
    } catch {
      throw new PaymentError(
        502,
        'INVALID_RESPONSE',
        submission,
        correlationId,
      )
    }

    if (!validatePaymentResponse(
      kind,
      operation,
      response.status,
      response.headers.get('Content-Type') ?? '',
      payload,
    )) {
      throw new PaymentError(
        502,
        'INVALID_RESPONSE',
        submission,
        correlationId,
      )
    }

    if (response.status !== expectedStatus) {
      const problem = payload as {
        code: string
        correlation_id: string
      }

      if (problem.correlation_id !== correlationId) {
        throw new PaymentError(
          502,
          'INVALID_RESPONSE',
          submission,
          correlationId,
        )
      }

      const uncertain = submission && (
        response.status >= 500 ||
        problem.code === 'OUTCOME_UNCERTAIN' ||
        problem.code === 'IDEMPOTENCY_CONFLICT' ||
        problem.code === 'INVALID_TRANSACTION_STATE'
      )

      throw new PaymentError(
        response.status,
        problem.code,
        uncertain,
        correlationId,
        response.headers.get('Retry-After') ?? undefined,
      )
    }

    return {
      payload: payload as T,
      location: response.headers.get('Location'),
    }
  }

  async quote(payment: PaymentRequest): Promise<PaymentQuote> {
    const schema = payment.kind === 'GMT'
      ? 'GMTQuoteRequest'
      : 'WireQuoteRequest'

    if (!validatePaymentSchema(schema, payment.request)) {
      throw new PaymentError(422, 'VALIDATION_FAILED')
    }

    const { payload } = await this.request<PaymentQuote>(
      payment.kind,
      'quote',
      paymentEndpoints(payment.kind).quote,
      201,
      payment.request,
    )

    if (
      !sameId(
        payload.source_account_id,
        payment.request.source_account_id,
      ) ||
      payload.source_amount !== payment.request.source_amount ||
      payload.target_currency !== payment.request.target_currency ||
      isQuoteExpired(payload) ||
      !isQuoteDebitConsistent(payload)
    ) {
      throw new PaymentError(502, 'INVALID_QUOTE')
    }

    return payload
  }

  async submit(
    kind: PaymentKind,
    confirmation: PaymentConfirmation,
    idempotencyKey: string,
  ): Promise<PaymentAcceptance> {
    if (
      !validatePaymentSchema('PaymentConfirmation', confirmation) ||
      !idempotencyPattern.test(idempotencyKey)
    ) {
      throw new PaymentError(422, 'VALIDATION_FAILED')
    }

    const { payload, location } =
      await this.request<PaymentAcceptance>(
        kind,
        'submit',
        paymentEndpoints(kind).submit,
        202,
        confirmation,
        idempotencyKey,
      )

    const expectedPath =
      paymentEndpoints(kind).status(payload.payment_id)

    // Never follow an arbitrary Location supplied by a response.
    // Require the approved same-origin status resource.
    let validLocation = false

    try {
      if (location) {
        const resolved = new URL(location, window.location.origin)

        validLocation =
          resolved.origin === window.location.origin &&
          resolved.pathname === expectedPath &&
          !resolved.search &&
          !resolved.hash &&
          !resolved.username &&
          !resolved.password
      }
    } catch {
      validLocation = false
    }

    if (!validLocation) {
      throw new PaymentError(
        502,
        'INVALID_ACCEPTANCE_LOCATION',
        true,
      )
    }

    return payload
  }

  async status(
    kind: PaymentKind,
    paymentId: string,
  ): Promise<PaymentStatusResponse> {
    if (!isUuid(paymentId)) {
      throw new PaymentError(422, 'VALIDATION_FAILED')
    }

    const { payload } =
      await this.request<PaymentStatusResponse>(
        kind,
        'status',
        paymentEndpoints(kind).status(paymentId),
        200,
      )

    if (!sameId(payload.payment_id, paymentId)) {
      throw new PaymentError(502, 'INVALID_RESPONSE')
    }

    return payload
  }
}
