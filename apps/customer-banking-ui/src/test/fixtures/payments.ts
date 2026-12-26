import type {
  PaymentPort,
  PaymentRequest,
  PaymentQuote,
  PaymentAcceptance,
  PaymentStatusResponse,
} from '../../domain/payments'

export const fixtureAccount = {
  account_id: '00000000-0000-4000-8000-000000000011',
  currency: 'CAD',
  status: 'ACTIVE' as const,
}

export const fixturePaymentId =
  '00000000-0000-4000-8000-000000000041'

export const fixtureQuoteId =
  '00000000-0000-4000-8000-000000000031'

export function fixtureQuote(
  payment: PaymentRequest,
  now = Date.now(),
): PaymentQuote {
  return {
    quote_id: fixtureQuoteId,
    source_account_id: payment.request.source_account_id,
    source_currency: 'CAD',
    target_currency: 'USD',
    source_amount: '500.0000',
    target_amount: '350.0000',
    exchange_rate: '0.70000000',
    fee_amount: payment.kind === 'GMT'
      ? '5.0000'
      : '15.0000',
    total_debit_amount: payment.kind === 'GMT'
      ? '505.0000'
      : '515.0000',
    created_at: new Date(now).toISOString(),
    expires_at: new Date(now + 300000).toISOString(),
  }
}

export function createFixturePaymentPort(): PaymentPort {
  let quote: PaymentQuote | undefined
  let acceptance: PaymentAcceptance | undefined

  return {
    async quote(payment) {
      // Fixed synthetic scenario; never a production fallback.
      if (
        payment.request.source_amount !== '500.0000' ||
        payment.request.target_currency !== 'USD' ||
        payment.request.source_account_id !== fixtureAccount.account_id
      ) {
        throw new Error('Unsupported synthetic fixture scenario')
      }

      quote = fixtureQuote(payment)
      acceptance = undefined

      return { ...quote }
    },

    async submit(_kind, confirmation) {
      if (!quote || confirmation.quote_id !== quote.quote_id) {
        throw new Error('Invalid synthetic confirmation')
      }

      acceptance ??= {
        payment_id: fixturePaymentId,
        status: 'PENDING',
        accepted_at: new Date().toISOString(),
      }

      return { ...acceptance }
    },

    async status(_kind, paymentId): Promise<PaymentStatusResponse> {
      if (
        !quote ||
        !acceptance ||
        paymentId !== acceptance.payment_id
      ) {
        throw new Error('Invalid synthetic payment reference')
      }

      return {
        payment_id: acceptance.payment_id,
        quote_id: quote.quote_id,
        status: 'SUCCESSFUL',
        source_account_id: quote.source_account_id,
        source_currency: quote.source_currency,
        source_amount: quote.source_amount,
        target_currency: quote.target_currency,
        target_amount: quote.target_amount,
        created_at: acceptance.accepted_at,
        updated_at: new Date().toISOString(),
      }
    },
  }
}
