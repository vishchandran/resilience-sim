import {
  useEffect,
  useState,
  useSyncExternalStore,
  type FormEvent,
} from 'react'

import { PaymentJourney } from '../application/payment-journey'

import {
  normalizePaymentAmount,
  isQuoteExpired,
  paymentStatusLabel,
  paymentStatusMessage,
  type PaymentKind,
  type PaymentRequest,
  type PaymentError,
} from '../domain/payments'

import { validatePaymentSchema } from '../infrastructure/payment-validator'

import { formatMoney } from './money'

import './payment-journey.css'

export interface PaymentAccount {
  account_id: string
  currency: string
  status: string
}

interface Props {
  kind: PaymentKind
  journey: PaymentJourney
  accounts: readonly PaymentAccount[]
  onBack: () => void
}

interface PaymentFields {
  account: string
  amount: string
  currency: string
  name: string
  reference: string
  country: string
  bank: string
  address: string
  purpose: string
}

function emptyFields(): PaymentFields {
  return {
    account: '',
    amount: '',
    currency: '',
    name: '',
    reference: '',
    country: '',
    bank: '',
    address: '',
    purpose: '',
  }
}

function errorMessage(error: PaymentError): string {
  switch (error.code) {
    case 'QUOTE_EXPIRED':
      return 'Your quote has expired. Request a new quote.'
    case 'INSUFFICIENT_FUNDS':
      return 'The selected account has insufficient available funds.'
    case 'AUTHENTICATION_REQUIRED':
    case 'AUTHENTICATION_REJECTED':
      return 'Authentication is required before continuing.'
    case 'VALIDATION_FAILED':
      return 'Please review the payment details.'
    case 'ACCOUNT_UNAVAILABLE':
      return 'The selected account is unavailable.'
    case 'RATE_LIMIT_EXCEEDED':
      return 'Too many requests. Please wait before continuing.'
    case 'IDEMPOTENCY_CONFLICT':
    case 'INVALID_TRANSACTION_STATE':
      return 'The payment requires reconciliation. Do not submit it again.'
    default:
      return 'The request could not be completed. Please review its status before continuing.'
  }
}

export function PaymentJourneyScreen({
  kind,
  journey,
  accounts,
  onBack,
}: Props) {
  const state = useSyncExternalStore(
    journey.subscribe,
    journey.getSnapshot,
  )

  const [fields, setFields] = useState(emptyFields)
  const [validation, setValidation] = useState('')
  const [now, setNow] = useState(Date.now)

  useEffect(() => {
    const timer = window.setInterval(
      () => setNow(Date.now()),
      1000,
    )

    return () => window.clearInterval(timer)
  }, [])

  const activeAccounts = accounts.filter(
    account => account.status === 'ACTIVE',
  )

  const selected = activeAccounts.find(
    account => account.account_id === fields.account,
  )

  const locked = [
    'submitting',
    'uncertain',
  ].includes(state.phase)

  const quoteRetryBlocked =
    state.phase === 'details' &&
    now < state.retryNotBefore

  const quoteRetrySeconds = Math.max(
    0,
    Math.ceil((state.retryNotBefore - now) / 1000),
  )

  const quote = state.quote
  const expired = quote ? isQuoteExpired(quote, now) : false

  const recoveryBlocked =
    state.recoveryAttempts >= 2 ||
    state.error?.code === 'IDEMPOTENCY_CONFLICT' ||
    state.error?.code === 'INVALID_TRANSACTION_STATE'

  function update(name: keyof PaymentFields, value: string) {
    setFields(previous => ({
      ...previous,
      [name]: value,
    }))
    setValidation('')
  }

  function requestQuote(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()

    const amount = normalizePaymentAmount(fields.amount)

    if (!selected || !amount) {
      setValidation('Select an active account and enter a valid positive amount.')
      return
    }

    const beneficiary = {
      name: fields.name.trim(),
      account_reference: fields.reference.trim(),
      country: fields.country.trim().toUpperCase(),
    }

    const common = {
      source_account_id: selected.account_id,
      source_amount: amount,
      target_currency: fields.currency.trim().toUpperCase(),
      payment_purpose: fields.purpose.trim(),
    }

    const payment: PaymentRequest = kind === 'GMT'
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
              bank_identifier: fields.bank.trim().toUpperCase(),
              address: fields.address.trim(),
            },
          },
        }

    if (!validatePaymentSchema(
      kind === 'GMT' ? 'GMTQuoteRequest' : 'WireQuoteRequest',
      payment.request,
    )) {
      setValidation('Please enter valid beneficiary and payment details.')
      return
    }

    setValidation('')
    void journey.requestQuote(payment, selected.currency)
  }

  function edit() {
    if (journey.edit()) setValidation('')
  }

  function newPayment() {
    if (journey.startNewPayment()) {
      setFields(emptyFields())
      setValidation('')
    }
  }

  const currentStatus =
    state.status?.status ?? state.acceptance?.status

  return (
    <section className="payment-journey">
      <header className="payment-heading">
        <h1>
          {kind === 'GMT'
            ? 'Global Money Transfer'
            : 'International Wire Payment'}
        </h1>
        <button
          type="button"
          className="payment-secondary"
          disabled={locked || state.statusBusy}
          onClick={onBack}
        >
          Back to accounts
        </button>
      </header>

      {validation && (
        <p role="alert" className="payment-error">
          {validation}
        </p>
      )}

      {state.error && state.phase !== 'uncertain' && (
        <div role="alert" className="payment-error">
          <p>{errorMessage(state.error)}</p>
          {state.error.correlationId && (
            <small>
              Reference: {state.error.correlationId}
            </small>
          )}
        </div>
      )}

      {(state.phase === 'details' ||
        state.phase === 'quoting') && (
        <form
          className="payment-panel"
          onSubmit={requestQuote}
        >
          <fieldset disabled={state.phase === 'quoting'}>
            <legend>Payment details</legend>

            <label>
              Source account
              <select
                required
                value={fields.account}
                onChange={event =>
                  update('account', event.target.value)}
              >
                <option value="">Select account</option>
                {activeAccounts.map(account => (
                  <option
                    key={account.account_id}
                    value={account.account_id}
                  >
                    {account.currency} ••
                    {account.account_id.slice(-4)}
                  </option>
                ))}
              </select>
            </label>

            <div className="payment-grid">
              <label>
                Amount to send
                {selected ? ` (${selected.currency})` : ''}
                <input
                  required
                  inputMode="decimal"
                  maxLength={21}
                  value={fields.amount}
                  onChange={event =>
                    update('amount', event.target.value)}
                />
              </label>

              <label>
                Target currency
                <input
                  required
                  maxLength={3}
                  pattern="[A-Za-z]{3}"
                  placeholder="USD"
                  value={fields.currency}
                  onChange={event =>
                    update('currency', event.target.value)}
                />
              </label>
            </div>

            <h2>Beneficiary details</h2>

            <label>
              Beneficiary name
              <input
                required
                maxLength={140}
                value={fields.name}
                onChange={event =>
                  update('name', event.target.value)}
              />
            </label>

            <label>
              Account reference
              <input
                required
                maxLength={64}
                autoComplete="off"
                value={fields.reference}
                onChange={event =>
                  update('reference', event.target.value)}
              />
            </label>

            <label>
              Country code
              <input
                required
                maxLength={2}
                pattern="[A-Za-z]{2}"
                placeholder="US"
                value={fields.country}
                onChange={event =>
                  update('country', event.target.value)}
              />
            </label>

            {kind === 'WIRE' && (
              <>
                <label>
                  Bank identifier (BIC/SWIFT)
                  <input
                    required
                    maxLength={11}
                    value={fields.bank}
                    onChange={event =>
                      update('bank', event.target.value)}
                  />
                </label>

                <label>
                  Beneficiary address
                  <textarea
                    required
                    maxLength={256}
                    value={fields.address}
                    onChange={event =>
                      update('address', event.target.value)}
                  />
                </label>
              </>
            )}

            <label>
              Payment purpose
              <input
                required
                maxLength={140}
                value={fields.purpose}
                onChange={event =>
                  update('purpose', event.target.value)}
              />
            </label>

            {quoteRetryBlocked && (
              <p role="status">
                Please wait {quoteRetrySeconds} seconds
                before requesting another quote.
              </p>
            )}

            <button
              className="payment-primary"
              type="submit"
              disabled={quoteRetryBlocked}
            >
              {state.phase === 'quoting'
                ? 'Retrieving quote…'
                : 'Get quote'}
            </button>
          </fieldset>
        </form>
      )}

      {quote && (
        state.phase === 'review' ||
        state.phase === 'submitting'
      ) && (
        <section className="payment-panel">
          <h2>Review your payment</h2>

          <div className="payment-amount">
            <span>Beneficiary receives</span>
            <strong>
              {formatMoney(quote.target_amount, quote.target_currency)}
            </strong>
          </div>

          <dl className="payment-summary">
            <dt>Beneficiary</dt>
            <dd>{fields.name}</dd>

            <dt>Account reference</dt>
            <dd>••{fields.reference.slice(-4)}</dd>

            <dt>Country</dt>
            <dd>{fields.country.toUpperCase()}</dd>

            {kind === 'WIRE' && (
              <>
                <dt>Bank identifier</dt>
                <dd>{fields.bank.toUpperCase()}</dd>
                <dt>Beneficiary address</dt>
                <dd>{fields.address}</dd>
              </>
            )}

            <dt>Payment purpose</dt>
            <dd>{fields.purpose}</dd>

            <dt>Source account</dt>
            <dd>
              {quote.source_currency} ••
              {quote.source_account_id.slice(-4)}
            </dd>

            <dt>Amount sent</dt>
            <dd>
              {formatMoney(quote.source_amount, quote.source_currency)}
            </dd>

            <dt>Exchange rate</dt>
            <dd>
              1 {quote.source_currency} =
              {' '}{quote.exchange_rate} {quote.target_currency}
            </dd>

            <dt>Fee</dt>
            <dd>
              {formatMoney(quote.fee_amount, quote.source_currency)}
            </dd>

            <dt>Total debit</dt>
            <dd>
              <strong>
                {formatMoney(quote.total_debit_amount, quote.source_currency)}
              </strong>
            </dd>

            <dt>Quote expires</dt>
            <dd>{new Date(quote.expires_at).toLocaleString()}</dd>
          </dl>

          {expired && state.phase === 'review' && (
            <p role="alert" className="payment-error">
              This quote has expired. Request a new quote.
            </p>
          )}

          <p>
            By confirming, you authorize submission of this
            payment using the quoted terms.
          </p>

          <button
            className="payment-primary"
            disabled={expired || state.phase === 'submitting'}
            onClick={() => void journey.confirm()}
          >
            {state.phase === 'submitting'
              ? 'Submitting…'
              : 'Confirm and submit'}
          </button>

          <button
            className="payment-secondary"
            disabled={state.phase === 'submitting'}
            onClick={edit}
          >
            Edit payment
          </button>
        </section>
      )}

      {state.phase === 'uncertain' && (
        <section className="payment-panel" role="alert">
          <h2>Payment outcome not confirmed</h2>

          <p>
            Your payment may have been accepted. Do not
            create another payment for the same instruction.
          </p>

          {state.error?.correlationId && (
            <p>
              Request reference: {state.error.correlationId}
            </p>
          )}

          {recoveryBlocked ? (
            <p>
              Further recovery attempts are unavailable.
              Reconciliation is required before resubmission.
            </p>
          ) : (
            <>
              <p>
                Recover the original submission without
                creating a new payment instruction.
              </p>

              <button
                className="payment-primary"
                disabled={now < state.retryNotBefore}
                onClick={() => void journey.recover()}
              >
                Recover original submission
              </button>

              <small>
                Recovery attempts: {state.recoveryAttempts}/2
              </small>
            </>
          )}
        </section>
      )}

      {state.phase === 'rejected' && (
        <section className="payment-panel">
          <h2>Payment not accepted</h2>
          <button
            className="payment-primary"
            onClick={edit}
          >
            Review payment details
          </button>
        </section>
      )}

      {state.phase === 'accepted' &&
        state.acceptance &&
        currentStatus && (
        <section className="payment-panel">
          <h2>
            {state.status ? 'Payment status' : 'Payment submitted'}
          </h2>

          <div
            className="payment-amount"
            role="status"
            aria-live="polite"
          >
            <strong>{paymentStatusLabel(currentStatus)}</strong>
            <p>{paymentStatusMessage(currentStatus)}</p>
          </div>

          <dl className="payment-summary">
            <dt>Payment reference</dt>
            <dd>{state.acceptance.payment_id}</dd>

            {quote && (
              <>
                <dt>Amount sent</dt>
                <dd>
                  {formatMoney(quote.source_amount, quote.source_currency)}
                </dd>
                <dt>Beneficiary amount</dt>
                <dd>
                  {formatMoney(quote.target_amount, quote.target_currency)}
                </dd>
              </>
            )}

            <dt>Last reported</dt>
            <dd>
              {new Date(
                state.status?.updated_at ??
                state.acceptance.accepted_at,
              ).toLocaleString()}
            </dd>
          </dl>

          {state.error && (
            <p>
              The latest status could not be retrieved.
              The last known status is displayed above.
            </p>
          )}

          <button
            className="payment-primary"
            disabled={
              state.statusBusy ||
              now < state.retryNotBefore
            }
            onClick={() => void journey.refreshStatus()}
          >
            {state.statusBusy
              ? 'Retrieving status…'
              : 'View latest status'}
          </button>

          <button
            className="payment-secondary"
            disabled={state.statusBusy}
            onClick={newPayment}
          >
            New payment
          </button>
        </section>
      )}
    </section>
  )
}
