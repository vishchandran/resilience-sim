import { describe, expect, it } from 'vitest'

import {
  isQuoteDebitConsistent,
  type PaymentQuote,
} from './payments'

function quote(
  source: string,
  fee: string,
  total: string,
): PaymentQuote {
  return {
    quote_id: '00000000-0000-4000-8000-000000000001',
    source_account_id: '00000000-0000-4000-8000-000000000002',
    source_currency: 'CAD',
    target_currency: 'USD',
    source_amount: source,
    target_amount: '350.0000',
    exchange_rate: '0.70000000',
    fee_amount: fee,
    total_debit_amount: total,
    created_at: '2026-12-26T14:00:00Z',
    expires_at: '2026-12-26T14:05:00Z',
  }
}

describe('Exact payment debit consistency', () => {
  it.each([
    ['500.0000', '5.0000', '505.0000'],
    ['500.0000', '0.0000', '500.0000'],
    ['0.0001', '0.0002', '0.0003'],
    ['0.1000', '0.2000', '0.3000'],
    ['9999999999999998.9999', '0.0001',
      '9999999999999999.0000'],
  ])('accepts exact debit %s + %s = %s',
    (source, fee, total) => {
      expect(
        isQuoteDebitConsistent(quote(source, fee, total)),
      ).toBe(true)
    },
  )

  it.each([
    ['500.0000', '5.0000', '550.0000'],
    ['500.0000', '5.0000', '500.0000'],
    ['500.0000', '5.0000', '504.9999'],
    ['500.0000', '-5.0000', '495.0000'],
    ['500.0000', '5', '505.0000'],
    ['500', '5.0000', '505.0000'],
    ['0.0000', '5.0000', '5.0000'],
    ['9999999999999999.9999', '0.0001',
      '10000000000000000.0000'],
  ])('rejects inconsistent debit %s + %s = %s',
    (source, fee, total) => {
      expect(
        isQuoteDebitConsistent(quote(source, fee, total)),
      ).toBe(false)
    },
  )
})
