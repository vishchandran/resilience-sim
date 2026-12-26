import { act, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import { AccountDashboard } from './AccountDashboard'
import {
  BankingError,
  type Account,
  type AccountBalance,
  type BankingPort,
  type Posting,
  type PostingHistory,
} from '../domain/accounts'

const accountId = '11111111-1111-4111-8111-111111111111'
const otherId = '22222222-2222-4222-8222-222222222222'

const account: Account = {
  account_id: accountId,
  currency: 'CAD',
  status: 'ACTIVE',
}

const otherAccount: Account = {
  account_id: otherId,
  currency: 'USD',
  status: 'ACTIVE',
}

const balance: AccountBalance = {
  account_id: accountId,
  currency: 'CAD',
  posted_balance: '1250.7500',
  reserved_balance: '100.2500',
  available_balance: '1150.5000',
  as_of: '2026-12-25T12:00:00Z',
}

const otherBalance: AccountBalance = {
  ...balance,
  account_id: otherId,
  currency: 'USD',
  posted_balance: '2500.0000',
  reserved_balance: '0.0000',
  available_balance: '2500.0000',
}

const posting: Posting = {
  posting_id: 'synthetic-posting-001',
  journal_id: '33333333-3333-4333-8333-333333333333',
  transaction_id: null,
  direction: 'DEBIT',
  amount: '100.2500',
  currency: 'CAD',
  posted_at: '2026-12-25T11:00:00Z',
}

const credit: Posting = {
  ...posting,
  posting_id: 'synthetic-posting-002',
  direction: 'CREDIT',
  amount: '500.0000',
}

function deferred<T>() {
  let resolve!: (value: T) => void

  const promise = new Promise<T>((complete) => {
    resolve = complete
  })

  return { promise, resolve }
}

function setup(configure?: (banking: BankingPort) => void) {
  const banking: BankingPort = {
    listAccounts: vi.fn().mockResolvedValue({
      accounts: [account, otherAccount],
    }),

    getBalance: vi
      .fn()
      .mockImplementation(async (id: string) =>
        id === accountId ? balance : otherBalance,
      ),

    getHistory: vi.fn().mockImplementation(async (id: string) => ({
      postings: id === accountId ? [posting] : [],
      next_cursor: null,
    })),
  }

  configure?.(banking)

  const onSessionExpired = vi.fn()
  const user = userEvent.setup()

  render(<AccountDashboard banking={banking} onSessionExpired={onSessionExpired} />)

  return { banking, onSessionExpired, user }
}

async function ready() {
  await screen.findByText('CAD 1,150.50')
}

describe('Customer account dashboard', () => {
  it('retrieves customer accounts and initial account details', async () => {
    const { banking } = setup()

    await ready()

    expect(banking.listAccounts).toHaveBeenCalledTimes(1)
    expect(banking.getBalance).toHaveBeenCalledWith(accountId)
    expect(banking.getHistory).toHaveBeenCalledWith(accountId)
  })

  it('displays available, posted and reserved balances', async () => {
    setup()

    await ready()

    expect(screen.getByText('CAD 1,150.50')).toBeInTheDocument()
    expect(screen.getByText('CAD 1,250.75')).toBeInTheDocument()
    expect(screen.getByText('CAD 100.25')).toBeInTheDocument()
  })

  it('does not expose internal four-decimal formatting', async () => {
    setup()

    await ready()

    expect(screen.queryByText('1150.5000', { exact: false })).not.toBeInTheDocument()
  })

  it('displays posting direction and amount', async () => {
    setup()

    await ready()

    expect(screen.getByText('Debit')).toBeInTheDocument()
    expect(screen.getByText('−CAD 100.25')).toBeInTheDocument()
  })

  it('disables GMT and Wire navigation', async () => {
    setup()

    await ready()

    expect(screen.getByRole('button', { name: 'GMT' })).toBeDisabled()
    expect(screen.getByRole('button', { name: 'Wire' })).toBeDisabled()
  })

  it('handles an empty account list', async () => {
    const { banking } = setup((port) => {
      vi.mocked(port.listAccounts).mockResolvedValue({
        accounts: [],
      })
    })

    expect(await screen.findByText('No accounts available')).toBeInTheDocument()

    expect(banking.getBalance).not.toHaveBeenCalled()
    expect(banking.getHistory).not.toHaveBeenCalled()
  })

  it('handles an empty posting history', async () => {
    setup((port) => {
      vi.mocked(port.getHistory).mockResolvedValue({
        postings: [],
        next_cursor: null,
      })
    })

    expect(
      await screen.findByText('No posted transactions available.'),
    ).toBeInTheDocument()
  })

  it('switches accounts without retaining previous account data', async () => {
    const { banking, user } = setup()

    await ready()

    await user.selectOptions(screen.getByLabelText('Select account'), otherId)

    expect(await screen.findAllByText('USD 2,500.00')).toHaveLength(2)

    expect(screen.queryByText('CAD 1,150.50')).not.toBeInTheDocument()

    expect(screen.queryByText('Debit')).not.toBeInTheDocument()

    expect(banking.getBalance).toHaveBeenCalledWith(otherId)
    expect(banking.getHistory).toHaveBeenCalledWith(otherId)
  })

  it('refreshes the selected account details', async () => {
    const { banking, user } = setup()

    await ready()

    vi.mocked(banking.getBalance).mockResolvedValue({
      ...balance,
      available_balance: '1200.0000',
    })

    await user.click(screen.getByRole('button', { name: 'Refresh' }))

    expect(await screen.findByText('CAD 1,200.00')).toBeInTheDocument()

    expect(banking.getBalance).toHaveBeenCalledTimes(2)
  })

  it('loads the next page using the server cursor', async () => {
    const { banking, user } = setup((port) => {
      vi.mocked(port.getHistory)
        .mockResolvedValueOnce({
          postings: [posting],
          next_cursor: 'next-page',
        })
        .mockResolvedValueOnce({
          postings: [credit],
          next_cursor: null,
        })
    })

    await ready()

    await user.click(
      screen.getByRole('button', {
        name: 'Load more transactions',
      }),
    )

    expect(await screen.findByText('+CAD 500.00')).toBeInTheDocument()

    expect(screen.getByText('−CAD 100.25')).toBeInTheDocument()

    expect(banking.getHistory).toHaveBeenLastCalledWith(accountId, 'next-page')

    expect(
      screen.queryByRole('button', {
        name: 'Load more transactions',
      }),
    ).not.toBeInTheDocument()
  })

  it('deduplicates overlapping posting pages', async () => {
    const { user } = setup((port) => {
      vi.mocked(port.getHistory)
        .mockResolvedValueOnce({
          postings: [posting],
          next_cursor: 'next-page',
        })
        .mockResolvedValueOnce({
          postings: [posting, credit],
          next_cursor: null,
        })
    })

    await ready()

    await user.click(
      screen.getByRole('button', {
        name: 'Load more transactions',
      }),
    )

    await screen.findByText('+CAD 500.00')

    expect(screen.getAllByText('−CAD 100.25')).toHaveLength(1)
  })

  it('rejects a repeated pagination cursor', async () => {
    const { user } = setup((port) => {
      vi.mocked(port.getHistory).mockResolvedValue({
        postings: [posting],
        next_cursor: 'repeated-page',
      })
    })

    await ready()

    await user.click(
      screen.getByRole('button', {
        name: 'Load more transactions',
      }),
    )

    expect(await screen.findByRole('alert')).toHaveTextContent('could not be verified')
  })

  it('preserves existing data when pagination fails', async () => {
    const { user } = setup((port) => {
      vi.mocked(port.getHistory)
        .mockResolvedValueOnce({
          postings: [posting],
          next_cursor: 'next-page',
        })
        .mockRejectedValueOnce(new BankingError(503))
    })

    await ready()

    await user.click(
      screen.getByRole('button', {
        name: 'Load more transactions',
      }),
    )

    expect(await screen.findByRole('alert')).toHaveTextContent('temporarily unavailable')

    expect(screen.getByText('−CAD 100.25')).toBeInTheDocument()
    expect(screen.getByText('CAD 1,150.50')).toBeInTheDocument()
  })

  it('rejects mismatched balance currency', async () => {
    setup((port) => {
      vi.mocked(port.getBalance).mockResolvedValue({
        ...balance,
        currency: 'USD',
      })
    })

    expect(await screen.findByRole('alert')).toHaveTextContent('could not be verified')

    expect(screen.queryByText('USD 1,150.50')).not.toBeInTheDocument()
  })

  it('rejects mismatched posting currency', async () => {
    setup((port) => {
      vi.mocked(port.getHistory).mockResolvedValue({
        postings: [{ ...posting, currency: 'USD' }],
        next_cursor: null,
      })
    })

    expect(await screen.findByRole('alert')).toHaveTextContent('could not be verified')
  })

  it.each([403, 404])('handles unavailable account response %i', async (status) => {
    setup((port) => {
      vi.mocked(port.getBalance).mockRejectedValue(new BankingError(status))
    })

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'selected account is unavailable',
    )
  })

  it('handles gateway capacity rejection', async () => {
    setup((port) => {
      vi.mocked(port.listAccounts).mockRejectedValue(new BankingError(429))
    })

    expect(await screen.findByRole('alert')).toHaveTextContent('Too many requests')
  })

  it('handles gateway unavailability', async () => {
    setup((port) => {
      vi.mocked(port.listAccounts).mockRejectedValue(new BankingError(503))
    })

    expect(await screen.findByRole('alert')).toHaveTextContent('temporarily unavailable')
  })

  it('recovers from an account list failure through manual refresh', async () => {
    const { user } = setup((port) => {
      vi.mocked(port.listAccounts)
        .mockRejectedValueOnce(new BankingError(503))
        .mockResolvedValueOnce({ accounts: [account] })
    })

    await screen.findByRole('alert')

    await user.click(screen.getByRole('button', { name: 'Refresh' }))

    await ready()

    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  })

  it('signals session expiry during account retrieval', async () => {
    const { onSessionExpired } = setup((port) => {
      vi.mocked(port.listAccounts).mockRejectedValue(new BankingError(401))
    })

    await waitFor(() => {
      expect(onSessionExpired).toHaveBeenCalledTimes(1)
    })
  })

  it('signals session expiry during balance retrieval', async () => {
    const { onSessionExpired } = setup((port) => {
      vi.mocked(port.getBalance).mockRejectedValue(new BankingError(401))
    })

    await waitFor(() => {
      expect(onSessionExpired).toHaveBeenCalledTimes(1)
    })
  })

  it('signals session expiry during pagination', async () => {
    const { user, onSessionExpired } = setup((port) => {
      vi.mocked(port.getHistory)
        .mockResolvedValueOnce({
          postings: [posting],
          next_cursor: 'next-page',
        })
        .mockRejectedValueOnce(new BankingError(401))
    })

    await ready()

    await user.click(
      screen.getByRole('button', {
        name: 'Load more transactions',
      }),
    )

    await waitFor(() => {
      expect(onSessionExpired).toHaveBeenCalledTimes(1)
    })
  })

  it('discards delayed responses from a previous account', async () => {
    const pending = deferred<AccountBalance>()

    const { banking, user } = setup((port) => {
      vi.mocked(port.getBalance).mockImplementation(async (id) =>
        id === accountId ? pending.promise : otherBalance,
      )
    })

    await screen.findByLabelText('Select account')

    await waitFor(() => {
      expect(banking.getBalance).toHaveBeenCalledWith(accountId)
    })

    await user.selectOptions(screen.getByLabelText('Select account'), otherId)

    await screen.findAllByText('USD 2,500.00')

    await act(async () => {
      pending.resolve(balance)
      await pending.promise
    })

    expect(screen.queryByText('CAD 1,150.50')).not.toBeInTheDocument()

    expect(screen.getAllByText('USD 2,500.00')).toHaveLength(2)
  })

  it('discards delayed pagination after an account switch', async () => {
    const pending = deferred<PostingHistory>()

    const { banking, user } = setup((port) => {
      vi.mocked(port.getHistory).mockImplementation(async (id, cursor) => {
        if (id === otherId) {
          return { postings: [], next_cursor: null }
        }

        if (cursor) return pending.promise

        return {
          postings: [posting],
          next_cursor: 'next-page',
        }
      })
    })

    await ready()

    await user.click(
      screen.getByRole('button', {
        name: 'Load more transactions',
      }),
    )

    expect(banking.getHistory).toHaveBeenCalledWith(accountId, 'next-page')

    await user.selectOptions(screen.getByLabelText('Select account'), otherId)

    await screen.findAllByText('USD 2,500.00')

    await act(async () => {
      pending.resolve({
        postings: [credit],
        next_cursor: null,
      })

      await pending.promise
    })

    expect(screen.queryByText('+CAD 500.00')).not.toBeInTheDocument()

    expect(screen.getByText('No posted transactions available.')).toBeInTheDocument()
  })
})
