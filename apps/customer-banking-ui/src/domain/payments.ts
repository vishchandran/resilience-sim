export type PaymentKind = 'GMT' | 'WIRE';

export type PaymentStatus =
  | 'PENDING'
  | 'SUCCESSFUL'
  | 'REJECTED'
  | 'FAILED';

export interface Beneficiary {
  name: string;
  account_reference: string;
  country: string;
}

export interface WireBeneficiary extends Beneficiary {
  bank_identifier: string;
  address: string;
}

export interface GMTQuoteRequest {
  source_account_id: string;
  source_amount: string;
  target_currency: string;
  beneficiary: Beneficiary;
  payment_purpose: string;
}

export interface WireQuoteRequest extends GMTQuoteRequest {
  beneficiary: WireBeneficiary;
}

export type PaymentRequest =
  | { kind: 'GMT'; request: GMTQuoteRequest }
  | { kind: 'WIRE'; request: WireQuoteRequest };

export interface PaymentQuote {
  quote_id: string;
  source_account_id: string;
  source_currency: string;
  target_currency: string;
  source_amount: string;
  target_amount: string;
  exchange_rate: string;
  fee_amount: string;
  total_debit_amount: string;
  created_at: string;
  expires_at: string;
}

export interface PaymentConfirmation {
  quote_id: string;
  confirmed: true;
}

export interface PaymentAcceptance {
  payment_id: string;
  status: 'PENDING';
  accepted_at: string;
}

export interface PaymentStatusResponse {
  payment_id: string;
  quote_id: string;
  status: PaymentStatus;
  source_account_id: string;
  source_amount: string;
  source_currency: string;
  target_amount: string;
  target_currency: string;
  created_at: string;
  updated_at: string;
}

const positiveMoney =
  /^(?:[1-9][0-9]{0,15}\.[0-9]{4}|0\.(?!0000)[0-9]{4})$/;

export function normalizePaymentAmount(
  input: string
): string | null {
  const value = input.trim();

  if (!/^(?:0|[1-9][0-9]{0,15})(?:\.[0-9]{1,4})?$/.test(value)) {
    return null;
  }

  const [whole, fraction = ''] = value.split('.');
  const normalized = `${whole}.${fraction.padEnd(4, '0')}`;

  return positiveMoney.test(normalized)
    ? normalized
    : null;
}

export function isQuoteExpired(
  quote: PaymentQuote,
  now: number = Date.now()
): boolean {
  const created = Date.parse(quote.created_at);
  const expiry = Date.parse(quote.expires_at);

  return (
    !Number.isFinite(created) ||
    !Number.isFinite(expiry) ||
    !Number.isFinite(now) ||
    expiry <= created ||
    expiry <= now
  );
}

export function paymentStatusLabel(
  status: PaymentStatus
): string {
  switch (status) {
    case 'PENDING':
      return 'Pending';
    case 'SUCCESSFUL':
      return 'Successful';
    case 'REJECTED':
      return 'Rejected';
    case 'FAILED':
      return 'Failed';
  }
}

export function paymentStatusMessage(
  status: PaymentStatus
): string {
  switch (status) {
    case 'PENDING':
      return 'Your payment is being processed.';
    case 'SUCCESSFUL':
      return 'Your payment has been reported successful.';
    case 'REJECTED':
      return 'Your payment request was rejected.';
    case 'FAILED':
      return 'Your payment has been reported unsuccessful.';
  }
}

export function paymentEndpoints(kind: PaymentKind) {
  const collection = kind === 'GMT'
    ? '/api/v1/gmt/transfers'
    : '/api/v1/wire/payments';

  return {
    quote: kind === 'GMT'
      ? '/api/v1/gmt/quotes'
      : '/api/v1/wire/quotes',
    submit: collection,
    status: (paymentId: string) =>
      `${collection}/${encodeURIComponent(paymentId)}`,
  };
}

export interface PaymentPort {
  quote(payment: PaymentRequest): Promise<PaymentQuote>;

  submit(
    kind: PaymentKind,
    confirmation: PaymentConfirmation,
    idempotencyKey: string,
  ): Promise<PaymentAcceptance>;

  status(
    kind: PaymentKind,
    paymentId: string,
  ): Promise<PaymentStatusResponse>;
}

export class PaymentError extends Error {
  readonly status: number;
  readonly code: string;
  readonly uncertain: boolean;
  readonly correlationId?: string;
  readonly retryAfter?: string;

  constructor(
    status: number,
    code: string,
    uncertain = false,
    correlationId?: string,
    retryAfter?: string,
  ) {
    super('Payment request unsuccessful');
    this.name = 'PaymentError';
    this.status = status;
    this.code = code;
    this.uncertain = uncertain;
    this.correlationId = correlationId;
    this.retryAfter = retryAfter;
  }
}


export function isQuoteDebitConsistent(
  quote: PaymentQuote,
): boolean {
  const nonNegativeMoney =
    /^(?:0|[1-9][0-9]{0,15})\.[0-9]{4}$/;

  if (
    !positiveMoney.test(quote.source_amount) ||
    !nonNegativeMoney.test(quote.fee_amount) ||
    !positiveMoney.test(quote.total_debit_amount)
  ) {
    return false;
  }

  const units = (value: string): bigint =>
    BigInt(value.replace('.', ''));

  return (
    units(quote.source_amount) +
    units(quote.fee_amount) ===
    units(quote.total_debit_amount)
  );
}
