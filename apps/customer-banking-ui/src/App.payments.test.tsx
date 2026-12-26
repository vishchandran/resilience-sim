import {
  render,
  screen,
  fireEvent,
  waitFor,
} from '@testing-library/react'

import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'

import App from './App'
import { SessionManager } from './application/session-manager'
import type { AuthenticationPort } from './domain/authentication'
import { PaymentError } from './domain/payments'

import {
  createFixturePaymentPort,
  fixtureAccount,
} from './test/fixtures/payments'

function setup(paymentsEnabled = true) {
  const authentication: AuthenticationPort = {
    login: vi.fn().mockImplementation(async () => ({
      accessToken: 'synthetic-access-token',
      expiresAt: Date.now() + 900000,
    })),
    refresh: vi.fn(),
    logout: vi.fn().mockResolvedValue(undefined),
  }

  const manager = new SessionManager(authentication)
  const fixture = createFixturePaymentPort()

  const payments = {
    quote: vi.fn(fixture.quote),
    submit: vi.fn(fixture.submit),
    status: vi.fn(fixture.status),
  }

  const banking = {
    listAccounts: vi.fn().mockResolvedValue({
      accounts: [fixtureAccount],
    }),
    getBalance: vi.fn().mockResolvedValue({
      account_id: fixtureAccount.account_id,
      currency: 'CAD',
      posted_balance: '1250.7500',
      reserved_balance: '0.0000',
      available_balance: '1250.7500',
      as_of: new Date().toISOString(),
    }),
    getHistory: vi.fn().mockResolvedValue({
      postings: [],
      next_cursor: null,
    }),
  }

  const user = userEvent.setup()

  render(
    <App
      sessionManager={manager}
      bankingClient={banking}
      paymentClient={payments}
      paymentsEnabled={paymentsEnabled}
    />,
  )

  return {
    authentication,
    manager,
    payments,
    banking,
    user,
  }
}

async function login(
  user: ReturnType<typeof userEvent.setup>,
  username = 'synthetic-customer',
) {
  await user.type(
    screen.getByLabelText('Username'),
    username,
  )

  await user.type(
    screen.getByLabelText('Password'),
    'synthetic-password',
  )

  await user.click(
    screen.getByRole('button', { name: 'Sign in' }),
  )

  await screen.findByRole('heading', {
    name: 'Your accounts',
  })
}

async function openGMT(
  user: ReturnType<typeof userEvent.setup>,
) {
  const button = await screen.findByRole('button', {
    name: 'GMT',
  })

  await waitFor(() => expect(button).toBeEnabled())
  await user.click(button)

  await screen.findByRole('heading', {
    name: 'Global Money Transfer',
  })
}

async function uncertainSubmission(
  context: ReturnType<typeof setup>,
) {
  context.payments.submit.mockRejectedValueOnce(
    new PaymentError(504, 'UPSTREAM_TIMEOUT', true),
  )

  await login(context.user)
  await openGMT(context.user)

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

  await context.user.click(
    screen.getByRole('button', { name: 'Get quote' }),
  )

  await screen.findByRole('heading', {
    name: 'Review your payment',
  })

  await context.user.click(
    screen.getByRole('button', {
      name: 'Confirm and submit',
    }),
  )

  await screen.findByRole('heading', {
    name: 'Payment outcome not confirmed',
  })
}

afterEach(() => {
  vi.restoreAllMocks()
})

describe('Authenticated payment session boundaries', () => {
  it('does not expose payment access before authentication', () => {
    const { payments, banking } = setup()

    expect(
      screen.queryByRole('button', { name: 'GMT' }),
    ).not.toBeInTheDocument()

    expect(
      screen.queryByRole('button', { name: 'Wire' }),
    ).not.toBeInTheDocument()

    expect(banking.listAccounts).not.toHaveBeenCalled()
    expect(payments.quote).not.toHaveBeenCalled()
    expect(payments.submit).not.toHaveBeenCalled()
  })

  it('keeps payment navigation disabled when activation is off', async () => {
    const { user, payments, banking } = setup(false)

    await login(user)

    await waitFor(() => {
      expect(banking.listAccounts).toHaveBeenCalled()
    })

    expect(
      screen.getByRole('button', { name: 'GMT' }),
    ).toBeDisabled()

    expect(
      screen.getByRole('button', { name: 'Wire' }),
    ).toBeDisabled()

    expect(payments.quote).not.toHaveBeenCalled()
  })

  it('opens authenticated GMT without a duplicate account-list request', async () => {
    const { user, banking, payments } = setup()

    await login(user)
    await openGMT(user)

    expect(banking.listAccounts).toHaveBeenCalledTimes(1)
    expect(payments.quote).not.toHaveBeenCalled()
    expect(payments.submit).not.toHaveBeenCalled()
  })

  it('opens authenticated Wire navigation', async () => {
    const { user, payments } = setup()

    await login(user)

    const button = screen.getByRole('button', {
      name: 'Wire',
    })

    await waitFor(() => expect(button).toBeEnabled())
    await user.click(button)

    expect(
      await screen.findByLabelText('Bank identifier (BIC/SWIFT)'),
    ).toBeInTheDocument()

    expect(payments.submit).not.toHaveBeenCalled()
  })

  it('retains unresolved payment state when sign-out is cancelled', async () => {
    const context = setup()

    const confirmation = vi.spyOn(window, 'confirm')
      .mockReturnValue(false)

    await uncertainSubmission(context)

    await context.user.click(
      screen.getByRole('button', { name: 'Sign out' }),
    )

    expect(confirmation).toHaveBeenCalledWith(
      expect.stringContaining('outcome remains unresolved'),
    )

    expect(context.authentication.logout)
      .not.toHaveBeenCalled()

    expect(
      screen.getByRole('heading', {
        name: 'Payment outcome not confirmed',
      }),
    ).toBeInTheDocument()

    expect(context.payments.submit).toHaveBeenCalledTimes(1)
  })

  it('permits explicit sign-out during an unresolved payment', async () => {
    const context = setup()

    vi.spyOn(window, 'confirm').mockReturnValue(true)

    await uncertainSubmission(context)

    await context.user.click(
      screen.getByRole('button', { name: 'Sign out' }),
    )

    await screen.findByRole('heading', {
      name: 'Welcome back',
    })

    await waitFor(() => {
      expect(context.authentication.logout)
        .toHaveBeenCalledTimes(1)
    })

    await expect(
      context.manager.getAccessToken(),
    ).rejects.toThrow()

    expect(context.payments.submit).toHaveBeenCalledTimes(1)
  })

  it('does not replay an unresolved payment in a subsequent customer session', async () => {
    const context = setup()

    vi.spyOn(window, 'confirm').mockReturnValue(true)

    await uncertainSubmission(context)

    await context.user.click(
      screen.getByRole('button', { name: 'Sign out' }),
    )

    await screen.findByRole('heading', {
      name: 'Welcome back',
    })

    await waitFor(() => {
      expect(context.authentication.logout)
        .toHaveBeenCalledTimes(1)
    })

    await login(context.user, 'another-synthetic-customer')
    await openGMT(context.user)

    expect(
      screen.getByLabelText('Beneficiary name'),
    ).toHaveValue('')

    expect(
      screen.queryByRole('button', {
        name: 'Recover original submission',
      }),
    ).not.toBeInTheDocument()

    expect(context.payments.submit).toHaveBeenCalledTimes(1)
    expect(context.payments.quote).toHaveBeenCalledTimes(1)
    expect(context.payments.status).not.toHaveBeenCalled()
  })
})
