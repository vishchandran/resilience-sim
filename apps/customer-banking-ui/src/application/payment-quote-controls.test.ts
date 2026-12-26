import { describe, expect, it, vi } from 'vitest'

import { PaymentJourney } from './payment-journey'

import {
  PaymentError,
  type PaymentPort,
  type PaymentRequest,
  type PaymentQuote,
} from '../domain/payments'

const now = Date.parse('2026-12-26T14:00:00Z')

const request: PaymentRequest = {
  kind: 'GMT',
  request: {
    source_account_id:
      '00000000-0000-4000-8000-000000000002',
    source_amount: '500.0000',
    target_currency: 'USD',
    beneficiary: {
      name: 'Synthetic Beneficiary',
      account_reference: 'DEMO-001',
      country: 'US',
    },
    payment_purpose: 'Synthetic validation',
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
  created_at: new Date(now).toISOString(),
  expires_at: new Date(now + 300000).toISOString(),
}

function setup() {
  let clock = now

  const port = {
    quote: vi.fn<PaymentPort['quote']>()
      .mockResolvedValue(quote),
    submit: vi.fn<PaymentPort['submit']>(),
    status: vi.fn<PaymentPort['status']>(),
  }

  const journey = new PaymentJourney(port, () => clock)

  return {
    port,
    journey,
    advance: (milliseconds: number) => {
      clock += milliseconds
    },
  }
}

describe('Application quotation controls', () => {
  it('rejects inconsistent debit before confirmation', async () => {
    const { port, journey } = setup()

    port.quote.mockResolvedValueOnce({
      ...quote,
      total_debit_amount: '550.0000',
    })

    await journey.requestQuote(request, 'CAD')

    expect(journey.getSnapshot().phase).toBe('details')
    expect(journey.getSnapshot().error?.code)
      .toBe('INVALID_QUOTE')

    await journey.confirm()

    expect(port.submit).not.toHaveBeenCalled()
  })

  it('honors the quotation Retry-After deadline', async () => {
    const { port, journey, advance } = setup()

    port.quote.mockRejectedValueOnce(
      new PaymentError(
        429,
        'RATE_LIMIT_EXCEEDED',
        false,
        undefined,
        '30',
      ),
    )

    await journey.requestQuote(request, 'CAD')
    await journey.requestQuote(request, 'CAD')

    expect(port.quote).toHaveBeenCalledTimes(1)

    advance(29999)

    await journey.requestQuote(request, 'CAD')

    expect(port.quote).toHaveBeenCalledTimes(1)

    advance(1)

    await journey.requestQuote(request, 'CAD')

    expect(port.quote).toHaveBeenCalledTimes(2)
    expect(journey.getSnapshot().phase).toBe('review')
  })

  it('does not bypass rate limiting by editing details', async () => {
    const { port, journey } = setup()

    port.quote.mockRejectedValueOnce(
      new PaymentError(
        429,
        'RATE_LIMIT_EXCEEDED',
        false,
        undefined,
        '30',
      ),
    )

    await journey.requestQuote(request, 'CAD')

    expect(journey.edit()).toBe(true)

    await journey.requestQuote(request, 'CAD')

    expect(port.quote).toHaveBeenCalledTimes(1)
  })
})
