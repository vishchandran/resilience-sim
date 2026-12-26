import {
  afterEach,
  beforeEach,
  describe,
  expect,
  it,
  vi,
} from 'vitest'

import { PaymentClient } from './payment-client'

import type {
  PaymentRequest,
  PaymentKind,
} from '../domain/payments'

import {
  fixtureAccount,
  fixtureQuote,
  fixturePaymentId,
  fixtureQuoteId,
} from '../test/fixtures/payments'

const key = crypto.randomUUID()

function payment(kind: PaymentKind = 'GMT'): PaymentRequest {
  const common = {
    source_account_id: fixtureAccount.account_id,
    source_amount: '500.0000',
    target_currency: 'USD',
    payment_purpose: 'Family support',
  }

  const beneficiary = {
    name: 'Synthetic Beneficiary',
    account_reference: 'DEMO-001',
    country: 'US',
  }

  return kind === 'GMT'
    ? {
        kind: 'GMT',
        request: { ...common, beneficiary },
      }
    : {
        kind: 'WIRE',
        request: {
          ...common,
          beneficiary: {
            ...beneficiary,
            bank_identifier: 'DEMOUS33',
            address: '100 Example Street',
          },
        },
      }
}

const confirmation = {
  quote_id: fixtureQuoteId,
  confirmed: true as const,
}

function acceptance() {
  return {
    payment_id: fixturePaymentId,
    status: 'PENDING',
    accepted_at: new Date().toISOString(),
  }
}

function response(
  init: RequestInit,
  status: number,
  payload: unknown,
  overrides: Record<string, string> = {},
) {
  const correlation = new Headers(init.headers)
    .get('X-Correlation-ID') ?? ''

  return new Response(JSON.stringify(payload), {
    status,
    headers: {
      'Content-Type': status < 400
        ? 'application/json'
        : 'application/problem+json',
      'Cache-Control': 'no-store',
      'X-Correlation-ID': correlation,
      ...overrides,
    },
  })
}

const problemDefinitions: Record<string, { type: string; retryable: boolean }> = {
  "ACCESS_DENIED": {
    "retryable": false,
    "type": "urn:resilience-sim:problem:access-denied"
  },
  "ACCOUNT_UNAVAILABLE": {
    "retryable": false,
    "type": "urn:resilience-sim:problem:account-unavailable"
  },
  "AUTHENTICATION_REJECTED": {
    "retryable": false,
    "type": "urn:resilience-sim:problem:authentication-rejected"
  },
  "AUTHENTICATION_REQUIRED": {
    "retryable": false,
    "type": "urn:resilience-sim:problem:authentication-required"
  },
  "IDEMPOTENCY_CONFLICT": {
    "retryable": false,
    "type": "urn:resilience-sim:problem:idempotency-conflict"
  },
  "INSUFFICIENT_FUNDS": {
    "retryable": false,
    "type": "urn:resilience-sim:problem:insufficient-funds"
  },
  "INTERNAL_ERROR": {
    "retryable": false,
    "type": "urn:resilience-sim:problem:internal-error"
  },
  "INVALID_TRANSACTION_STATE": {
    "retryable": false,
    "type": "urn:resilience-sim:problem:invalid-transaction-state"
  },
  "MALFORMED_REQUEST": {
    "retryable": false,
    "type": "urn:resilience-sim:problem:malformed-request"
  },
  "OUTCOME_UNCERTAIN": {
    "retryable": false,
    "type": "urn:resilience-sim:problem:outcome-uncertain"
  },
  "QUOTE_EXPIRED": {
    "retryable": false,
    "type": "urn:resilience-sim:problem:quote-expired"
  },
  "RATE_LIMIT_EXCEEDED": {
    "retryable": true,
    "type": "urn:resilience-sim:problem:rate-limit-exceeded"
  },
  "RESOURCE_NOT_FOUND": {
    "retryable": false,
    "type": "urn:resilience-sim:problem:resource-not-found"
  },
  "SERVICE_UNAVAILABLE": {
    "retryable": true,
    "type": "urn:resilience-sim:problem:service-unavailable"
  },
  "UPSTREAM_TIMEOUT": {
    "retryable": false,
    "type": "urn:resilience-sim:problem:upstream-timeout"
  },
  "VALIDATION_FAILED": {
    "retryable": false,
    "type": "urn:resilience-sim:problem:validation-failed"
  }
}

function problem(
  init: RequestInit,
  status: number,
  code: string,
) {
  const definition = problemDefinitions[code]

  if (!definition) {
    throw new Error(`Unknown contract problem: ${code}`)
  }

  return {
    type: definition.type,
    title: 'Synthetic payment error',
    status,
    detail: 'Controlled test response',
    code,
    correlation_id: new Headers(init.headers)
      .get('X-Correlation-ID'),
    retryable: definition.retryable,
  }
}

function setup() {
  const session = {
    getAccessToken: vi.fn()
      .mockResolvedValue('synthetic-access-token'),
  }

  const fetchMock = vi.fn<typeof fetch>()

  vi.stubGlobal('fetch', fetchMock)

  return {
    client: new PaymentClient(session),
    session,
    fetchMock,
  }
}

function statusPath(kind: PaymentKind) {
  return kind === 'GMT'
    ? `/api/v1/gmt/transfers/${fixturePaymentId}`
    : `/api/v1/wire/payments/${fixturePaymentId}`
}

beforeEach(() => {
  vi.stubGlobal('location', {
    protocol: 'https:',
    origin: 'https://customer.test',
  })
})

afterEach(() => {
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
})

describe('payment HTTP client', () => {
  it.each(['GMT', 'WIRE'] as const)(
    '%s quotation uses the approved authenticated endpoint',
    async kind => {
      const { client, fetchMock } = setup()
      const request = payment(kind)

      fetchMock.mockImplementation(async (_, init) =>
        response(init!, 201, fixtureQuote(request)),
      )

      const result = await client.quote(request)

      expect(result.quote_id).toBe(fixtureQuoteId)

      const [path, init] = fetchMock.mock.calls[0]

      expect(path).toBe(
        `/api/v1/${kind.toLowerCase()}/quotes`,
      )

      expect(init).toMatchObject({
        method: 'POST',
        mode: 'same-origin',
        credentials: 'omit',
        cache: 'no-store',
        redirect: 'error',
      })

      const headers = new Headers(init?.headers)

      expect(headers.get('Authorization'))
        .toBe('Bearer synthetic-access-token')

      expect(headers.has('Idempotency-Key')).toBe(false)
      expect(headers.get('X-Correlation-ID')).toBeTruthy()
      expect(JSON.parse(String(init?.body)))
        .toEqual(request.request)
    },
  )

  it.each(['GMT', 'WIRE'] as const)(
    '%s submission includes the original idempotency key',
    async kind => {
      const { client, fetchMock } = setup()

      fetchMock.mockImplementation(async (_, init) =>
        response(init!, 202, acceptance(), {
          Location: statusPath(kind),
        }),
      )

      const result = await client.submit(
        kind,
        confirmation,
        key,
      )

      expect(result.status).toBe('PENDING')

      const [path, init] = fetchMock.mock.calls[0]

      expect(path).toBe(
        kind === 'GMT'
          ? '/api/v1/gmt/transfers'
          : '/api/v1/wire/payments',
      )

      expect(
        new Headers(init?.headers).get('Idempotency-Key'),
      ).toBe(key)

      expect(JSON.parse(String(init?.body)))
        .toEqual(confirmation)
    },
  )

  it.each(['GMT', 'WIRE'] as const)(
    '%s status retrieval uses GET without idempotency headers',
    async kind => {
      const { client, fetchMock } = setup()
      const quote = fixtureQuote(payment(kind))
      const accepted = acceptance()

      fetchMock.mockImplementation(async (_, init) =>
        response(init!, 200, {
          payment_id: fixturePaymentId,
          quote_id: fixtureQuoteId,
          status: 'SUCCESSFUL',
          source_account_id: quote.source_account_id,
          source_currency: quote.source_currency,
          source_amount: quote.source_amount,
          target_currency: quote.target_currency,
          target_amount: quote.target_amount,
          created_at: accepted.accepted_at,
          updated_at: accepted.accepted_at,
        }),
      )

      const result = await client.status(
        kind,
        fixturePaymentId,
      )

      expect(result.status).toBe('SUCCESSFUL')

      const [path, init] = fetchMock.mock.calls[0]

      expect(path).toBe(statusPath(kind))
      expect(init?.method).toBe('GET')
      expect(init?.body).toBeUndefined()

      expect(
        new Headers(init?.headers).has('Idempotency-Key'),
      ).toBe(false)
    },
  )

  it('rejects an insecure transport before network access', async () => {
    const { client, fetchMock } = setup()

    vi.stubGlobal('location', {
      protocol: 'http:',
      origin: 'http://customer.test',
    })

    await expect(client.quote(payment()))
      .rejects.toMatchObject({
        code: 'SECURE_TRANSPORT_REQUIRED',
      })

    expect(fetchMock).not.toHaveBeenCalled()
  })

  it('rejects a missing authenticated session', async () => {
    const { client, session, fetchMock } = setup()

    session.getAccessToken.mockRejectedValueOnce(
      new Error('Session expired'),
    )

    await expect(client.quote(payment()))
      .rejects.toMatchObject({
        code: 'AUTHENTICATION_REQUIRED',
      })

    expect(fetchMock).not.toHaveBeenCalled()
  })

  it.each([
    '',
    'short',
    'invalid key with spaces',
    'a'.repeat(129),
  ])('rejects invalid idempotency keys', async invalidKey => {
    const { client, fetchMock } = setup()

    await expect(
      client.submit('GMT', confirmation, invalidKey),
    ).rejects.toMatchObject({
      code: 'VALIDATION_FAILED',
    })

    expect(fetchMock).not.toHaveBeenCalled()
  })

  it('rejects invalid payment identifiers', async () => {
    const { client, fetchMock } = setup()

    await expect(
      client.status('GMT', '../another-resource'),
    ).rejects.toMatchObject({
      code: 'VALIDATION_FAILED',
    })

    expect(fetchMock).not.toHaveBeenCalled()
  })

  it('rejects nonpositive payment amounts', async () => {
    const { client, fetchMock } = setup()
    const request = payment()

    request.request.source_amount = '0.0000'

    await expect(client.quote(request))
      .rejects.toMatchObject({
        code: 'VALIDATION_FAILED',
      })

    expect(fetchMock).not.toHaveBeenCalled()
  })

  it('rejects numeric rather than decimal-string amounts', async () => {
    const { client, fetchMock } = setup()
    const request = payment()

    fetchMock.mockImplementation(async (_, init) =>
      response(init!, 201, {
        ...fixtureQuote(request),
        source_amount: 500,
      }),
    )

    await expect(client.quote(request))
      .rejects.toMatchObject({
        code: 'INVALID_RESPONSE',
      })
  })

  it('rejects a mismatched quote amount', async () => {
    const { client, fetchMock } = setup()
    const request = payment()

    fetchMock.mockImplementation(async (_, init) =>
      response(init!, 201, {
        ...fixtureQuote(request),
        source_amount: '600.0000',
      }),
    )

    await expect(client.quote(request))
      .rejects.toMatchObject({
        code: 'INVALID_QUOTE',
      })
  })

  it('rejects an expired quotation', async () => {
    const { client, fetchMock } = setup()
    const request = payment()

    fetchMock.mockImplementation(async (_, init) =>
      response(
        init!,
        201,
        fixtureQuote(request, Date.now() - 600000),
      ),
    )

    await expect(client.quote(request))
      .rejects.toMatchObject({
        code: 'INVALID_QUOTE',
      })
  })

  const invalidHeaders: Record<string, string>[] = [
    { 'X-Correlation-ID': 'incorrect-correlation' },
    { 'Cache-Control': 'public, max-age=3600' },
    { 'Content-Type': 'text/html' },
  ]

  it.each(invalidHeaders)(
    'rejects invalid response headers',
    async headers => {
    const { client, fetchMock } = setup()
    const request = payment()

    fetchMock.mockImplementation(async (_, init) =>
      response(
        init!,
        201,
        fixtureQuote(request),
        headers,
      ),
    )

    await expect(client.quote(request))
      .rejects.toMatchObject({
        code: 'INVALID_RESPONSE',
      })
  })

  it.each([
    '',
    'https://external.test/payment',
    '/api/v1/gmt/transfers/incorrect',
    `${statusPath('GMT')}?redirect=true`,
    `${statusPath('GMT')}#fragment`,
  ])('rejects an invalid acceptance Location', async location => {
    const { client, fetchMock } = setup()

    fetchMock.mockImplementation(async (_, init) =>
      response(init!, 202, acceptance(), {
        Location: location,
      }),
    )

    await expect(
      client.submit('GMT', confirmation, key),
    ).rejects.toMatchObject({
      code: 'INVALID_ACCEPTANCE_LOCATION',
      uncertain: true,
    })

    expect(fetchMock).toHaveBeenCalledTimes(1)
  })

  it('does not interpret HTTP 202 as successful settlement', async () => {
    const { client, fetchMock } = setup()

    fetchMock.mockImplementation(async (_, init) =>
      response(init!, 202, {
        ...acceptance(),
        status: 'SUCCESSFUL',
      }, {
        Location: statusPath('GMT'),
      }),
    )

    await expect(
      client.submit('GMT', confirmation, key),
    ).rejects.toMatchObject({
      code: 'INVALID_RESPONSE',
      uncertain: true,
    })
  })

  it('preserves uncertainty after a network failure', async () => {
    const { client, fetchMock } = setup()

    fetchMock.mockRejectedValueOnce(
      new TypeError('Network unavailable'),
    )

    await expect(
      client.submit('GMT', confirmation, key),
    ).rejects.toMatchObject({
      code: 'OUTCOME_UNCERTAIN',
      uncertain: true,
    })

    expect(fetchMock).toHaveBeenCalledTimes(1)
  })

  it('does not automatically retry a failed quotation', async () => {
    const { client, fetchMock } = setup()

    fetchMock.mockRejectedValueOnce(
      new TypeError('Network unavailable'),
    )

    await expect(client.quote(payment()))
      .rejects.toMatchObject({
        code: 'SERVICE_UNAVAILABLE',
        uncertain: false,
      })

    expect(fetchMock).toHaveBeenCalledTimes(1)
  })

  it('preserves uncertainty for upstream timeout', async () => {
    const { client, fetchMock } = setup()

    fetchMock.mockImplementation(async (_, init) =>
      response(
        init!,
        504,
        problem(init!, 504, 'UPSTREAM_TIMEOUT'),
      ),
    )

    await expect(
      client.submit('GMT', confirmation, key),
    ).rejects.toMatchObject({
      status: 504,
      code: 'UPSTREAM_TIMEOUT',
      uncertain: true,
    })

    expect(fetchMock).toHaveBeenCalledTimes(1)
  })

  it('preserves uncertainty for idempotency conflicts', async () => {
    const { client, fetchMock } = setup()

    fetchMock.mockImplementation(async (_, init) =>
      response(
        init!,
        409,
        problem(init!, 409, 'IDEMPOTENCY_CONFLICT'),
      ),
    )

    await expect(
      client.submit('GMT', confirmation, key),
    ).rejects.toMatchObject({
      code: 'IDEMPOTENCY_CONFLICT',
      uncertain: true,
    })
  })

  it('distinguishes known insufficient-funds rejection', async () => {
    const { client, fetchMock } = setup()

    fetchMock.mockImplementation(async (_, init) =>
      response(
        init!,
        409,
        problem(init!, 409, 'INSUFFICIENT_FUNDS'),
      ),
    )

    await expect(
      client.submit('GMT', confirmation, key),
    ).rejects.toMatchObject({
      code: 'INSUFFICIENT_FUNDS',
      uncertain: false,
    })
  })

  it('retains the Retry-After response header', async () => {
    const { client, fetchMock } = setup()

    fetchMock.mockImplementation(async (_, init) =>
      response(
        init!,
        429,
        problem(init!, 429, 'RATE_LIMIT_EXCEEDED'),
        { 'Retry-After': '30' },
      ),
    )

    await expect(client.quote(payment()))
      .rejects.toMatchObject({
        status: 429,
        retryAfter: '30',
      })
  })

  it('rejects an incorrect problem type URI', async () => {
    const { client, fetchMock } = setup()

    fetchMock.mockImplementation(async (_, init) =>
      response(init!, 409, {
        ...problem(init!, 409, 'INSUFFICIENT_FUNDS'),
        type: 'https://example.test/problems/payment',
      }),
    )

    await expect(
      client.submit('GMT', confirmation, key),
    ).rejects.toMatchObject({
      status: 502,
      code: 'INVALID_RESPONSE',
      uncertain: true,
    })

    expect(fetchMock).toHaveBeenCalledTimes(1)
  })

  it('rejects an unsafe upstream timeout retryability flag', async () => {
    const { client, fetchMock } = setup()

    fetchMock.mockImplementation(async (_, init) =>
      response(init!, 504, {
        ...problem(init!, 504, 'UPSTREAM_TIMEOUT'),
        retryable: true,
      }),
    )

    await expect(
      client.submit('GMT', confirmation, key),
    ).rejects.toMatchObject({
      status: 502,
      code: 'INVALID_RESPONSE',
      uncertain: true,
    })

    expect(fetchMock).toHaveBeenCalledTimes(1)
  })

  it('rejects inconsistent problem correlation', async () => {
    const { client, fetchMock } = setup()

    fetchMock.mockImplementation(async (_, init) =>
      response(init!, 503, {
        ...problem(init!, 503, 'SERVICE_UNAVAILABLE'),
        correlation_id: 'different-request',
      }),
    )

    await expect(
      client.submit('GMT', confirmation, key),
    ).rejects.toMatchObject({
      code: 'INVALID_RESPONSE',
      uncertain: true,
    })
  })

  it('preserves uncertainty for malformed acceptance JSON', async () => {
    const { client, fetchMock } = setup()

    fetchMock.mockImplementation(async (_, init) =>
      new Response('{invalid-json', {
        status: 202,
        headers: {
          'Content-Type': 'application/json',
          'Cache-Control': 'no-store',
          'X-Correlation-ID':
            new Headers(init?.headers)
              .get('X-Correlation-ID') ?? '',
        },
      }),
    )

    await expect(
      client.submit('GMT', confirmation, key),
    ).rejects.toMatchObject({
      code: 'INVALID_RESPONSE',
      uncertain: true,
    })
  })
})
