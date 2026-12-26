import {
  PaymentError,
  isQuoteExpired,
  isQuoteDebitConsistent,
  type PaymentPort,
  type PaymentRequest,
  type PaymentQuote,
  type PaymentConfirmation,
  type PaymentAcceptance,
  type PaymentStatusResponse,
  type PaymentKind,
} from '../domain/payments'

export type JourneyPhase =
  | 'details'
  | 'quoting'
  | 'review'
  | 'submitting'
  | 'uncertain'
  | 'accepted'
  | 'rejected'

export interface JourneyState {
  phase: JourneyPhase
  quote?: PaymentQuote
  acceptance?: PaymentAcceptance
  status?: PaymentStatusResponse
  error?: PaymentError
  recoveryAttempts: number
  retryNotBefore: number
  statusBusy: boolean
}

interface SubmissionIdentity {
  kind: PaymentKind
  confirmation: PaymentConfirmation
  key: string
}

function initialState(): JourneyState {
  return {
    phase: 'details',
    recoveryAttempts: 0,
    retryNotBefore: 0,
    statusBusy: false,
  }
}

function asPaymentError(
  error: unknown,
  uncertain = false,
): PaymentError {
  return error instanceof PaymentError
    ? error
    : new PaymentError(
        0,
        uncertain ? 'OUTCOME_UNCERTAIN' : 'SERVICE_UNAVAILABLE',
        uncertain,
      )
}

function retryDeadline(
  value: string | undefined,
  now: number,
): number {
  if (!value) return now

  if (/^\d+$/.test(value)) {
    const seconds = Number(value)
    return Number.isFinite(seconds)
      ? now + seconds * 1000
      : Number.POSITIVE_INFINITY
  }

  const timestamp = Date.parse(value)

  return Number.isFinite(timestamp)
    ? Math.max(now, timestamp)
    : now
}

function sameId(left: string, right: string): boolean {
  return left.toLowerCase() === right.toLowerCase()
}

export class PaymentJourney {
  private readonly port: PaymentPort
  private readonly clock: () => number
  private readonly keyFactory: () => string
  private readonly listeners = new Set<() => void>()

  private state: JourneyState = initialState()
  private identity?: SubmissionIdentity
  private kind?: PaymentKind
  private revision = 0
  private quoteRetryNotBefore = 0

  constructor(
    port: PaymentPort,
    clock: () => number = Date.now,
    keyFactory: () => string = () => crypto.randomUUID(),
  ) {
    this.port = port
    this.clock = clock
    this.keyFactory = keyFactory
  }

  getSnapshot = (): JourneyState => this.state

  subscribe = (listener: () => void): (() => void) => {
    this.listeners.add(listener)
    return () => {
      this.listeners.delete(listener)
    }
  }

  private update(patch: Partial<JourneyState>): void {
    this.state = { ...this.state, ...patch }
    this.listeners.forEach((listener) => listener())
  }

  private locked(): boolean {
    return [
      'submitting',
      'uncertain',
      'accepted',
    ].includes(this.state.phase)
  }

  edit(): boolean {
    if (this.locked()) return false

    this.revision++
    this.identity = undefined
    this.kind = undefined
    this.update(initialState())
    this.update({
      quote: undefined,
      acceptance: undefined,
      status: undefined,
      error: undefined,
    })

    return true
  }

  startNewPayment(): boolean {
    if (
      this.state.phase !== 'accepted' ||
      this.state.statusBusy
    ) {
      return false
    }

    this.revision++
    this.identity = undefined
    this.kind = undefined
    this.state = initialState()
    this.listeners.forEach((listener) => listener())

    return true
  }

  async requestQuote(
    payment: PaymentRequest,
    sourceCurrency: string,
  ): Promise<void> {
    if (
      this.locked() ||
      this.state.phase === 'quoting' ||
      this.clock() < this.quoteRetryNotBefore
    ) {
      return
    }

    const revision = ++this.revision
    const request = structuredClone(payment)

    this.identity = undefined
    this.kind = undefined

    this.update({
      phase: 'quoting',
      quote: undefined,
      error: undefined,
      recoveryAttempts: 0,
      retryNotBefore: 0,
    })

    try {
      const quote = await this.port.quote(request)

      if (revision !== this.revision) return

      if (
        !sameId(
          quote.source_account_id,
          request.request.source_account_id,
        ) ||
        quote.source_currency !== sourceCurrency ||
        quote.source_amount !== request.request.source_amount ||
        quote.target_currency !== request.request.target_currency ||
        isQuoteExpired(quote, this.clock()) ||
        !isQuoteDebitConsistent(quote)
      ) {
        throw new PaymentError(502, 'INVALID_QUOTE')
      }

      this.kind = request.kind

      this.update({
        phase: 'review',
        quote: { ...quote },
      })
    } catch (error) {
      if (revision !== this.revision) return

      const failure = asPaymentError(error)

      this.quoteRetryNotBefore = retryDeadline(
        failure.retryAfter,
        this.clock(),
      )

      this.update({
        phase: 'details',
        error: failure,
        retryNotBefore: this.quoteRetryNotBefore,
      })
    }
  }

  async confirm(): Promise<void> {
    const quote = this.state.quote

    if (
      this.state.phase !== 'review' ||
      !quote ||
      !this.kind
    ) {
      return
    }

    if (isQuoteExpired(quote, this.clock())) {
      this.update({
        phase: 'rejected',
        error: new PaymentError(409, 'QUOTE_EXPIRED'),
      })
      return
    }

    this.identity = {
      kind: this.kind,
      confirmation: {
        quote_id: quote.quote_id,
        confirmed: true,
      },
      key: this.keyFactory(),
    }

    await this.send(false)
  }

  async recover(): Promise<void> {
    if (
      this.state.phase !== 'uncertain' ||
      !this.identity ||
      this.state.recoveryAttempts >= 2 ||
      this.clock() < this.state.retryNotBefore
    ) {
      return
    }

    const code = this.state.error?.code

    if (
      code === 'IDEMPOTENCY_CONFLICT' ||
      code === 'INVALID_TRANSACTION_STATE'
    ) {
      return
    }

    // Recovery intentionally does not reject an expired quote.
    // Existing durable acceptance must be resolved first.
    await this.send(true)
  }

  private async send(recovery: boolean): Promise<void> {
    const identity = this.identity

    if (!identity) return

    this.update({
      phase: 'submitting',
      error: undefined,
      recoveryAttempts:
        this.state.recoveryAttempts + (recovery ? 1 : 0),
    })

    try {
      const acceptance = await this.port.submit(
        identity.kind,
        { ...identity.confirmation },
        identity.key,
      )

      this.update({
        phase: 'accepted',
        acceptance: { ...acceptance },
        status: undefined,
        error: undefined,
      })
    } catch (error) {
      const failure = asPaymentError(error, true)

      // A failed recovery request does not establish the
      // outcome of the original submission.
      const uncertain = recovery || failure.uncertain

      this.update({
        phase: uncertain ? 'uncertain' : 'rejected',
        error: failure,
        retryNotBefore: Math.max(
          retryDeadline(failure.retryAfter, this.clock()),
          this.clock() +
            1000 * 2 ** this.state.recoveryAttempts,
        ),
      })
    }
  }

  async refreshStatus(): Promise<void> {
    const acceptance = this.state.acceptance
    const quote = this.state.quote
    const kind = this.kind

    if (
      this.state.phase !== 'accepted' ||
      !acceptance ||
      !quote ||
      !kind ||
      this.state.statusBusy ||
      this.clock() < this.state.retryNotBefore
    ) {
      return
    }

    this.update({
      statusBusy: true,
      error: undefined,
    })

    try {
      const status = await this.port.status(
        kind,
        acceptance.payment_id,
      )

      const previous = this.state.status

      if (
        !sameId(status.payment_id, acceptance.payment_id) ||
        !sameId(status.quote_id, quote.quote_id) ||
        !sameId(status.source_account_id, quote.source_account_id) ||
        status.source_amount !== quote.source_amount ||
        status.source_currency !== quote.source_currency ||
        status.target_amount !== quote.target_amount ||
        status.target_currency !== quote.target_currency ||
        Date.parse(status.updated_at) < Date.parse(status.created_at) ||
        (
          previous !== undefined &&
          Date.parse(status.updated_at) < Date.parse(previous.updated_at)
        ) ||
        (
          previous !== undefined &&
          previous.status !== 'PENDING' &&
          status.status !== previous.status
        )
      ) {
        throw new PaymentError(502, 'INVALID_RESPONSE')
      }

      this.update({
        status: { ...status },
        retryNotBefore: 0,
      })
    } catch (error) {
      const failure = asPaymentError(error)

      // Preserve the last authoritative status.
      this.update({
        error: failure,
        retryNotBefore: retryDeadline(
          failure.retryAfter,
          this.clock(),
        ),
      })
    } finally {
      this.update({ statusBusy: false })
    }
  }
}
