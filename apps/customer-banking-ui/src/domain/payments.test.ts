import { describe, expect, it } from 'vitest';

import {
  normalizePaymentAmount,
  isQuoteExpired,
  paymentEndpoints,
  paymentStatusLabel,
  paymentStatusMessage,
} from './payments';

import type { PaymentQuote } from './payments';

const quote: PaymentQuote = {
  quote_id: '00000000-0000-4000-8000-000000000001',
  source_account_id: '00000000-0000-4000-8000-000000000011',
  source_currency: 'CAD',
  target_currency: 'USD',
  source_amount: '500.0000',
  target_amount: '350.0000',
  exchange_rate: '0.70000000',
  fee_amount: '5.0000',
  total_debit_amount: '505.0000',
  created_at: '2026-12-26T14:00:00Z',
  expires_at: '2026-12-26T14:05:00Z',
};

describe('exact payment amount normalization', () => {
  it.each([
    ['500', '500.0000'],
    ['500.1', '500.1000'],
    ['500.12', '500.1200'],
    ['500.123', '500.1230'],
    ['500.1234', '500.1234'],
    ['0.0001', '0.0001'],
    [' 25.50 ', '25.5000'],
    ['9999999999999999.9999', '9999999999999999.9999'],
  ])('normalizes %s without floating point', (input, expected) => {
    expect(normalizePaymentAmount(input)).toBe(expected);
  });

  it.each([
    '',
    '0',
    '0.0000',
    '-1',
    '+1',
    '01',
    '1e3',
    '1,000',
    'NaN',
    'Infinity',
    '1.12345',
    '10000000000000000',
    '.50',
    '1.',
  ])('rejects invalid amount %s', (input) => {
    expect(normalizePaymentAmount(input)).toBeNull();
  });
});

describe('payment quote expiry', () => {
  it('accepts an unexpired quote', () => {
    expect(isQuoteExpired(
      quote,
      Date.parse('2026-12-26T14:04:59Z')
    )).toBe(false);
  });

  it('expires at the exact boundary', () => {
    expect(isQuoteExpired(
      quote,
      Date.parse('2026-12-26T14:05:00Z')
    )).toBe(true);
  });

  it('rejects expired quotes', () => {
    expect(isQuoteExpired(
      quote,
      Date.parse('2026-12-26T14:06:00Z')
    )).toBe(true);
  });

  it('rejects invalid expiry', () => {
    expect(isQuoteExpired({
      ...quote,
      expires_at: 'invalid',
    })).toBe(true);
  });

  it('rejects invalid creation time', () => {
    expect(isQuoteExpired({
      ...quote,
      created_at: 'invalid',
    })).toBe(true);
  });

  it('rejects reversed quote lifetime', () => {
    expect(isQuoteExpired({
      ...quote,
      expires_at: quote.created_at,
    })).toBe(true);
  });

  it('rejects invalid clock values', () => {
    expect(isQuoteExpired(quote, Number.NaN)).toBe(true);
  });
});

describe('payment contract endpoints', () => {
  it('maps GMT operations', () => {
    const endpoints = paymentEndpoints('GMT');

    expect(endpoints.quote).toBe('/api/v1/gmt/quotes');
    expect(endpoints.submit).toBe('/api/v1/gmt/transfers');
    expect(endpoints.status('id')).toBe(
      '/api/v1/gmt/transfers/id'
    );
  });

  it('maps Wire operations', () => {
    const endpoints = paymentEndpoints('WIRE');

    expect(endpoints.quote).toBe('/api/v1/wire/quotes');
    expect(endpoints.submit).toBe('/api/v1/wire/payments');
    expect(endpoints.status('id')).toBe(
      '/api/v1/wire/payments/id'
    );
  });

  it('encodes status path segments', () => {
    expect(paymentEndpoints('GMT').status('a/b')).toBe(
      '/api/v1/gmt/transfers/a%2Fb'
    );
  });
});

describe('payment status semantics', () => {
  it.each([
    ['PENDING', 'Pending'],
    ['SUCCESSFUL', 'Successful'],
    ['REJECTED', 'Rejected'],
    ['FAILED', 'Failed'],
  ] as const)('maps %s accurately', (status, label) => {
    expect(paymentStatusLabel(status)).toBe(label);
    expect(paymentStatusMessage(status)).not.toBe('');
  });

  it('does not represent pending as successful', () => {
    expect(paymentStatusMessage('PENDING')).not.toMatch(
      /successful|settled|completed/i
    );
  });
});
