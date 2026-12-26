import { describe, expect, it, vi } from 'vitest'
import { render, screen, fireEvent, waitFor } from '@testing-library/react'

import { PaymentJourneyScreen } from './PaymentJourneyScreen'
import { PaymentJourney } from '../application/payment-journey'
import { PaymentError, type PaymentKind } from '../domain/payments'

import {
  createFixturePaymentPort,
  fixtureAccount,
  fixturePaymentId,
} from '../test/fixtures/payments'

function setup(kind: PaymentKind = 'GMT') {
  const fixture = createFixturePaymentPort()

  const port = {
    quote: vi.fn(fixture.quote),
    submit: vi.fn(fixture.submit),
    status: vi.fn(fixture.status),
  }

  const journey = new PaymentJourney(
    port,
    Date.now,
    () => 'synthetic-payment-key-0001',
  )

  const onBack = vi.fn()

  render(
    <PaymentJourneyScreen
      kind={kind}
      journey={journey}
      accounts={[fixtureAccount]}
      onBack={onBack}
    />,
  )

  return { port, journey, onBack }
}

function enterDetails(kind: PaymentKind = 'GMT') {
  fireEvent.change(
    screen.getByLabelText('Source account'),
    { target: { value: fixtureAccount.account_id } },
  )

  const fields = [
    [/Amount to send/, '500'],
    ['Target currency', 'USD'],
    ['Beneficiary name', 'Alex Morgan'],
    ['Account reference', 'DEMO-ACCOUNT-001'],
    ['Country code', 'US'],
    ['Payment purpose', 'Family support'],
  ] as const

  for (const [label, value] of fields) {
    fireEvent.change(
      screen.getByLabelText(label),
      { target: { value } },
    )
  }

  if (kind === 'WIRE') {
    fireEvent.change(
      screen.getByLabelText('Bank identifier (BIC/SWIFT)'),
      { target: { value: 'DEMOUS33' } },
    )

    fireEvent.change(
      screen.getByLabelText('Beneficiary address'),
      { target: { value: '100 Example Street' } },
    )
  }
}

async function review(kind: PaymentKind = 'GMT') {
  enterDetails(kind)

  fireEvent.click(
    screen.getByRole('button', { name: 'Get quote' }),
  )

  await screen.findByRole('heading', {
    name: 'Review your payment',
  })
}

async function submit() {
  fireEvent.click(
    screen.getByRole('button', {
      name: 'Confirm and submit',
    }),
  )

  await screen.findByRole('heading', {
    name: 'Payment submitted',
  })
}

describe('GMT and Wire payment presentation', () => {
  it('renders GMT without Wire-specific fields', () => {
    setup()

    expect(
      screen.getByRole('heading', {
        name: 'Global Money Transfer',
      }),
    ).toBeInTheDocument()

    expect(
      screen.queryByLabelText('Bank identifier (BIC/SWIFT)'),
    ).not.toBeInTheDocument()
  })

  it('renders Wire-specific beneficiary fields', () => {
    setup('WIRE')

    expect(
      screen.getByLabelText('Bank identifier (BIC/SWIFT)'),
    ).toBeRequired()

    expect(
      screen.getByLabelText('Beneficiary address'),
    ).toBeRequired()
  })

  it.each(['GMT', 'WIRE'] as const)(
    '%s displays the correct quotation and total debit',
    async kind => {
      const { port } = setup(kind)

      await review(kind)

      expect(port.quote).toHaveBeenCalledTimes(1)

      expect(
        screen.getByText(
          kind === 'GMT' ? 'CAD 505.00' : 'CAD 515.00',
        ),
      ).toBeInTheDocument()

      expect(
        screen.getByText('USD 350.00'),
      ).toBeInTheDocument()

      expect(port.submit).not.toHaveBeenCalled()
    },
  )

  it('normalizes monetary values without floating point', async () => {
    const { port } = setup()

    await review()

    expect(port.quote).toHaveBeenCalledWith(
      expect.objectContaining({
        kind: 'GMT',
        request: expect.objectContaining({
          source_amount: '500.0000',
        }),
      }),
    )
  })

  it('includes Wire-specific beneficiary data', async () => {
    const { port } = setup('WIRE')

    await review('WIRE')

    expect(port.quote).toHaveBeenCalledWith(
      expect.objectContaining({
        kind: 'WIRE',
        request: expect.objectContaining({
          beneficiary: expect.objectContaining({
            bank_identifier: 'DEMOUS33',
            address: '100 Example Street',
          }),
        }),
      }),
    )
  })

  it('invalidates the quote when editing', async () => {
    const { journey, port } = setup()

    await review()

    fireEvent.click(
      screen.getByRole('button', { name: 'Edit payment' }),
    )

    expect(journey.getSnapshot().quote).toBeUndefined()
    expect(port.submit).not.toHaveBeenCalled()

    expect(
      screen.getByRole('button', { name: 'Get quote' }),
    ).toBeInTheDocument()
  })

  it.each(['GMT', 'WIRE'] as const)(
    '%s shows pending acceptance before authoritative status',
    async kind => {
      const { port } = setup(kind)

      await review(kind)
      await submit()

      expect(screen.getByText('Pending')).toBeInTheDocument()
      expect(screen.getByText(fixturePaymentId)).toBeInTheDocument()

      expect(
        screen.queryByText('Successful'),
      ).not.toBeInTheDocument()

      expect(port.status).not.toHaveBeenCalled()

      fireEvent.click(
        screen.getByRole('button', {
          name: 'View latest status',
        }),
      )

      await screen.findByText('Successful')

      expect(port.status).toHaveBeenCalledWith(
        kind,
        fixturePaymentId,
      )
    },
  )

  it('blocks navigation during an uncertain submission', async () => {
    const { port, onBack } = setup()

    port.submit.mockRejectedValueOnce(
      new PaymentError(504, 'UPSTREAM_TIMEOUT', true),
    )

    await review()

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Confirm and submit',
      }),
    )

    await screen.findByRole('heading', {
      name: 'Payment outcome not confirmed',
    })

    const back = screen.getByRole('button', {
      name: 'Back to accounts',
    })

    expect(back).toBeDisabled()

    fireEvent.click(back)

    expect(onBack).not.toHaveBeenCalled()

    expect(
      screen.queryByRole('button', { name: 'New payment' }),
    ).not.toBeInTheDocument()

    expect(
      screen.getByRole('button', {
        name: 'Recover original submission',
      }),
    ).toBeInTheDocument()
  })

  it('preserves last known status after retrieval failure', async () => {
    const { port } = setup()

    await review()
    await submit()

    port.status.mockRejectedValueOnce(
      new PaymentError(503, 'SERVICE_UNAVAILABLE'),
    )

    fireEvent.click(
      screen.getByRole('button', {
        name: 'View latest status',
      }),
    )

    await waitFor(() => {
      expect(
        screen.getByText(
          /The latest status could not be retrieved/,
        ),
      ).toBeInTheDocument()
    })

    expect(screen.getByText('Pending')).toBeInTheDocument()
  })

  it('does not display an uncertain outcome as failed', async () => {
    const { port } = setup()

    port.submit.mockRejectedValueOnce(
      new PaymentError(503, 'OUTCOME_UNCERTAIN', true),
    )

    await review()

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Confirm and submit',
      }),
    )

    await screen.findByRole('heading', {
      name: 'Payment outcome not confirmed',
    })

    expect(
      screen.queryByText('Failed'),
    ).not.toBeInTheDocument()
  })

  it('disables quotation during Retry-After', async () => {
    const { port } = setup()

    port.quote.mockRejectedValueOnce(
      new PaymentError(
        429,
        'RATE_LIMIT_EXCEEDED',
        false,
        undefined,
        '30',
      ),
    )

    enterDetails()

    fireEvent.click(
      screen.getByRole('button', { name: 'Get quote' }),
    )

    await screen.findByText(
      /Please wait .* seconds/,
    )

    const button = screen.getByRole('button', {
      name: 'Get quote',
    })

    expect(button).toBeDisabled()

    fireEvent.click(button)

    expect(port.quote).toHaveBeenCalledTimes(1)
  })

  it('permits correction after a known rejection', async () => {
    const { port } = setup()

    port.submit.mockRejectedValueOnce(
      new PaymentError(409, 'INSUFFICIENT_FUNDS'),
    )

    await review()

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Confirm and submit',
      }),
    )

    await screen.findByRole('heading', {
      name: 'Payment not accepted',
    })

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Review payment details',
      }),
    )

    expect(
      screen.getByRole('button', { name: 'Get quote' }),
    ).toBeInTheDocument()
  })
})
