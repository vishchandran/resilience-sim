import { describe, expect, it, vi } from 'vitest'

import { PaymentJourney } from './payment-journey'

import {
  PaymentError,
  type PaymentRequest,
  type PaymentQuote,
  type PaymentAcceptance,
  type PaymentStatusResponse,
} from '../domain/payments'

const request: PaymentRequest = {
  kind: 'GMT',
  request: {
    source_account_id: '00000000-0000-4000-8000-000000000011',
    source_amount: '500.0000',
    target_currency: 'USD',
    beneficiary: {
      name: 'Synthetic Beneficiary',
      account_reference: 'DEMO-001',
      country: 'US',
    },
    payment_purpose: 'Family support',
  },
}

const quote: PaymentQuote = {
  quote_id: '00000000-0000-4000-8000-000000000001',
  source_account_id: request.request.source_account_id,
  source_currency: 'CAD',
  target_currency: 'USD',
  source_amount: '500.0000',
  target_amount: '350.0000',
  exchange_rate: '0.70000000',
  fee_amount: '5.0000',
  total_debit_amount: '505.0000',
  created_at: '2026-12-26T14:00:00Z',
  expires_at: '2026-12-26T14:05:00Z',
}

const acceptance: PaymentAcceptance = {
  payment_id: '00000000-0000-4000-8000-000000000041',
  status: 'PENDING',
  accepted_at: '2026-12-26T14:01:00Z',
}

const status: PaymentStatusResponse = {
  payment_id: acceptance.payment_id,
  quote_id: quote.quote_id,
  status: 'SUCCESSFUL',
  source_account_id: quote.source_account_id,
  source_amount: quote.source_amount,
  source_currency: quote.source_currency,
  target_amount: quote.target_amount,
  target_currency: quote.target_currency,
  created_at: acceptance.accepted_at,
  updated_at: '2026-12-26T14:02:00Z',
}

function setup() {
  let now = Date.parse('2026-12-26T14:01:00Z')

  const port = {
    quote: vi.fn().mockResolvedValue(quote),
    submit: vi.fn().mockResolvedValue(acceptance),
    status: vi.fn().mockResolvedValue(status),
  }

  const keyFactory = vi.fn(() => 'synthetic-key-0001')

  const journey = new PaymentJourney(
    port,
    () => now,
    keyFactory,
  )

  return {
    journey,
    port,
    keyFactory,
    advance: (ms: number) => { now += ms },
  }
}

describe('payment application lifecycle', () => {
  it('starts in details', () => {
    expect(setup().journey.getSnapshot().phase).toBe('details')
  })

  it('retrieves a valid quote', async () => {
    const { journey } = setup()

    await journey.requestQuote(request, 'CAD')

    expect(journey.getSnapshot().phase).toBe('review')
  })

  it('rejects mismatched source currency', async () => {
    const { journey } = setup()

    await journey.requestQuote(request, 'EUR')

    expect(journey.getSnapshot().phase).toBe('details')
    expect(journey.getSnapshot().error?.code).toBe('INVALID_QUOTE')
  })

  it('rejects mismatched quoted amount', async () => {
    const { journey, port } = setup()

    port.quote.mockResolvedValue({
      ...quote,
      source_amount: '600.0000',
    })

    await journey.requestQuote(request, 'CAD')

    expect(journey.getSnapshot().error?.code).toBe('INVALID_QUOTE')
  })

  it('invalidates a quote when editing', async () => {
    const { journey } = setup()

    await journey.requestQuote(request, 'CAD')
    journey.edit()

    expect(journey.getSnapshot().quote).toBeUndefined()
  })

  it('ignores stale quote responses after editing', async () => {
    const { journey } = setup()

    const pending = journey.requestQuote(request, 'CAD')

    journey.edit()
    await pending

    expect(journey.getSnapshot().phase).toBe('details')
    expect(journey.getSnapshot().quote).toBeUndefined()
  })

  it('does not submit without a quote', async () => {
    const { journey, port } = setup()

    await journey.confirm()

    expect(port.submit).not.toHaveBeenCalled()
  })

  it('rejects expired initial confirmation', async () => {
    const { journey, port, advance } = setup()

    await journey.requestQuote(request, 'CAD')
    advance(300000)
    await journey.confirm()

    expect(port.submit).not.toHaveBeenCalled()
    expect(journey.getSnapshot().error?.code).toBe('QUOTE_EXPIRED')
  })

  it('submits only the confirmed quote and key', async () => {
    const { journey, port } = setup()

    await journey.requestQuote(request, 'CAD')
    await journey.confirm()

    expect(port.submit).toHaveBeenCalledWith(
      'GMT',
      { quote_id: quote.quote_id, confirmed: true },
      'synthetic-key-0001',
    )

    expect(journey.getSnapshot().phase).toBe('accepted')
    expect(journey.getSnapshot().acceptance?.status).toBe('PENDING')
    expect(journey.getSnapshot().status).toBeUndefined()
  })

  it('prevents concurrent duplicate submission', async () => {
    const { journey, port, keyFactory } = setup()

    await journey.requestQuote(request, 'CAD')

    await Promise.all([
      journey.confirm(),
      journey.confirm(),
      journey.confirm(),
    ])

    expect(port.submit).toHaveBeenCalledTimes(1)
    expect(keyFactory).toHaveBeenCalledTimes(1)
  })

  it('blocks editing after uncertain submission', async () => {
    const { journey, port } = setup()

    port.submit.mockRejectedValue(
      new PaymentError(504, 'UPSTREAM_TIMEOUT', true)
    )

    await journey.requestQuote(request, 'CAD')
    await journey.confirm()

    expect(journey.getSnapshot().phase).toBe('uncertain')
    expect(journey.edit()).toBe(false)
    expect(journey.startNewPayment()).toBe(false)
  })

  it('recovers using identical payload and key after expiry', async () => {
    const { journey, port, advance, keyFactory } = setup()

    port.submit.mockRejectedValueOnce(
      new PaymentError(504, 'UPSTREAM_TIMEOUT', true)
    )

    await journey.requestQuote(request, 'CAD')
    await journey.confirm()

    advance(300000)
    await journey.recover()

    expect(port.submit).toHaveBeenCalledTimes(2)
    expect(port.submit.mock.calls[0]).toEqual(
      port.submit.mock.calls[1]
    )
    expect(keyFactory).toHaveBeenCalledTimes(1)
    expect(journey.getSnapshot().phase).toBe('accepted')
  })

  it('honors Retry-After before recovery', async () => {
    const { journey, port, advance } = setup()

    port.submit.mockRejectedValueOnce(
      new PaymentError(
        503,
        'SERVICE_UNAVAILABLE',
        true,
        undefined,
        '30',
      )
    )

    await journey.requestQuote(request, 'CAD')
    await journey.confirm()

    advance(29000)
    await journey.recover()

    expect(port.submit).toHaveBeenCalledTimes(1)

    advance(1000)
    await journey.recover()

    expect(port.submit).toHaveBeenCalledTimes(2)
  })

  it('limits manual recovery attempts to two', async () => {
    const { journey, port, advance } = setup()

    port.submit.mockRejectedValue(
      new PaymentError(504, 'UPSTREAM_TIMEOUT', true)
    )

    await journey.requestQuote(request, 'CAD')
    await journey.confirm()

    for (let i = 0; i < 5; i++) {
      advance(10000)
      await journey.recover()
    }

    expect(port.submit).toHaveBeenCalledTimes(3)
    expect(journey.getSnapshot().recoveryAttempts).toBe(2)
    expect(journey.getSnapshot().phase).toBe('uncertain')
  })

  it('preserves uncertainty after recovery authentication failure', async () => {
    const { journey, port, advance } = setup()

    port.submit
      .mockRejectedValueOnce(
        new PaymentError(504, 'UPSTREAM_TIMEOUT', true)
      )
      .mockRejectedValueOnce(
        new PaymentError(401, 'AUTHENTICATION_REQUIRED')
      )

    await journey.requestQuote(request, 'CAD')
    await journey.confirm()

    advance(10000)
    await journey.recover()

    expect(journey.getSnapshot().phase).toBe('uncertain')
  })

  it('blocks recovery after idempotency conflict', async () => {
    const { journey, port, advance } = setup()

    port.submit.mockRejectedValue(
      new PaymentError(409, 'IDEMPOTENCY_CONFLICT', true)
    )

    await journey.requestQuote(request, 'CAD')
    await journey.confirm()

    advance(10000)
    await journey.recover()

    expect(port.submit).toHaveBeenCalledTimes(1)
  })

  it('permits editing after a known rejection', async () => {
    const { journey, port } = setup()

    port.submit.mockRejectedValue(
      new PaymentError(409, 'INSUFFICIENT_FUNDS')
    )

    await journey.requestQuote(request, 'CAD')
    await journey.confirm()

    expect(journey.getSnapshot().phase).toBe('rejected')
    expect(journey.edit()).toBe(true)
  })

  it('retrieves authoritative payment status', async () => {
    const { journey } = setup()

    await journey.requestQuote(request, 'CAD')
    await journey.confirm()
    await journey.refreshStatus()

    expect(journey.getSnapshot().status?.status).toBe('SUCCESSFUL')
  })

  it('preserves status after retrieval failure', async () => {
    const { journey, port } = setup()

    await journey.requestQuote(request, 'CAD')
    await journey.confirm()
    await journey.refreshStatus()

    port.status.mockRejectedValue(
      new PaymentError(503, 'SERVICE_UNAVAILABLE')
    )

    await journey.refreshStatus()

    expect(journey.getSnapshot().status?.status).toBe('SUCCESSFUL')
    expect(journey.getSnapshot().error?.status).toBe(503)
  })

  it('rejects a status belonging to another quote', async () => {
    const { journey, port } = setup()

    port.status.mockResolvedValue({
      ...status,
      quote_id: '00000000-0000-4000-8000-000000000099',
    })

    await journey.requestQuote(request, 'CAD')
    await journey.confirm()
    await journey.refreshStatus()

    expect(journey.getSnapshot().status).toBeUndefined()
    expect(journey.getSnapshot().error?.code).toBe('INVALID_RESPONSE')
  })

  it('rejects regression from a terminal status', async () => {
    const { journey, port } = setup()

    await journey.requestQuote(request, 'CAD')
    await journey.confirm()
    await journey.refreshStatus()

    port.status.mockResolvedValue({
      ...status,
      status: 'PENDING',
    })

    await journey.refreshStatus()

    expect(journey.getSnapshot().status?.status).toBe('SUCCESSFUL')
    expect(journey.getSnapshot().error?.code).toBe('INVALID_RESPONSE')
  })

  it('allows a new payment after known acceptance', async () => {
    const { journey } = setup()

    await journey.requestQuote(request, 'CAD')
    await journey.confirm()

    expect(journey.startNewPayment()).toBe(true)
    expect(journey.getSnapshot().phase).toBe('details')
    expect(journey.getSnapshot().acceptance).toBeUndefined()
  })
})
