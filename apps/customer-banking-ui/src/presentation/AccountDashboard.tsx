import { useEffect, useRef, useState } from 'react'
import {
  BankingError,
  type Account,
  type AccountBalance,
  type BankingPort,
  type Posting,
} from '../domain/accounts'
import { formatMoney } from './money'
import type { PaymentKind } from '../domain/payments'

interface DashboardProps {
  banking: BankingPort
  onSessionExpired: () => void
  onOpenPayment?: (kind: PaymentKind, accounts: Account[]) => void
}

function message(error: unknown): string {
  if (error instanceof BankingError) {
    switch (error.status) {
      case 403:
      case 404:
        return 'The selected account is unavailable.'
      case 429:
        return 'Too many requests. Please try again later.'
      case 502:
        return 'The account response could not be verified.'
    }
  }

  return 'Account information is temporarily unavailable.'
}

export function AccountDashboard({
  banking,
  onSessionExpired,
  onOpenPayment,
}: DashboardProps) {
  const [accounts, setAccounts] = useState<Account[]>([])
  const [selected, setSelected] = useState('')
  const [balance, setBalance] = useState<AccountBalance | null>(null)
  const [postings, setPostings] = useState<Posting[]>([])
  const [cursor, setCursor] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)
  const [loadingMore, setLoadingMore] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [historyError, setHistoryError] = useState<string | null>(null)
  const [revision, setRevision] = useState(0)
  const [accountsRevision, setAccountsRevision] = useState(0)

  const requestVersion = useRef(0)
  const paginationBusy = useRef(false)

  useEffect(() => {
    let active = true

    async function loadAccounts() {
      try {
        const result = await banking.listAccounts()

        if (!active) return

        setAccounts(result.accounts)
        setSelected(result.accounts[0]?.account_id ?? '')
        setLoading(result.accounts.length > 0)
        setError(null)
      } catch (failure) {
        if (!active) return

        setLoading(false)

        if (failure instanceof BankingError && failure.status === 401) {
          onSessionExpired()
          return
        }

        setError(message(failure))
      }
    }

    void loadAccounts()

    return () => {
      active = false
    }
  }, [banking, onSessionExpired, accountsRevision])

  useEffect(() => {
    if (!selected) return

    let active = true
    const version = ++requestVersion.current

    async function loadDetails() {
      try {
        const [nextBalance, history] = await Promise.all([
          banking.getBalance(selected),
          banking.getHistory(selected),
        ])

        if (!active || version !== requestVersion.current) {
          return
        }

        const account = accounts.find((item) => item.account_id === selected)

        if (
          !account ||
          nextBalance.currency !== account.currency ||
          history.postings.some((posting) => posting.currency !== account.currency)
        ) {
          throw new BankingError(502)
        }

        setBalance(nextBalance)
        setPostings(history.postings)
        setCursor(history.next_cursor)
        setError(null)
      } catch (failure) {
        if (!active || version !== requestVersion.current) {
          return
        }

        if (failure instanceof BankingError && failure.status === 401) {
          onSessionExpired()
          return
        }

        setError(message(failure))
      } finally {
        if (active && version === requestVersion.current) {
          setLoading(false)
        }
      }
    }

    void loadDetails()

    return () => {
      active = false
      requestVersion.current++
    }
  }, [accounts, banking, selected, revision, onSessionExpired])

  function clearDetails() {
    requestVersion.current++
    paginationBusy.current = false
    setBalance(null)
    setPostings([])
    setCursor(null)
    setError(null)
    setHistoryError(null)
    setLoadingMore(false)
    setLoading(true)
  }

  function selectAccount(accountId: string) {
    if (accountId === selected) return

    clearDetails()
    setSelected(accountId)
  }

  function refresh() {
    clearDetails()

    if (selected) {
      setRevision((value) => value + 1)
    } else {
      setAccountsRevision((value) => value + 1)
    }
  }

  async function loadMore() {
    if (!cursor || !selected || loading || paginationBusy.current) {
      return
    }

    paginationBusy.current = true
    const version = requestVersion.current
    const requestedCursor = cursor

    setLoadingMore(true)
    setHistoryError(null)

    try {
      const history = await banking.getHistory(selected, requestedCursor)

      if (version !== requestVersion.current) return

      const account = accounts.find((item) => item.account_id === selected)

      if (
        !account ||
        history.next_cursor === requestedCursor ||
        history.postings.some((posting) => posting.currency !== account.currency)
      ) {
        throw new BankingError(502)
      }

      setPostings((previous) => {
        const seen = new Set(previous.map((posting) => posting.posting_id))

        const next = [...previous]

        for (const posting of history.postings) {
          if (!seen.has(posting.posting_id)) {
            seen.add(posting.posting_id)
            next.push(posting)
          }
        }

        return next
      })

      setCursor(history.next_cursor)
    } catch (failure) {
      if (version !== requestVersion.current) return

      if (failure instanceof BankingError && failure.status === 401) {
        onSessionExpired()
        return
      }

      setHistoryError(message(failure))
    } finally {
      if (version === requestVersion.current) {
        paginationBusy.current = false
        setLoadingMore(false)
      }
    }
  }

  const selectedAccount = accounts.find((account) => account.account_id === selected)

  return (
    <main className="dashboard-layout">
      <nav className="banking-navigation" aria-label="Banking">
        <span className="navigation-label">Banking</span>

        <span className="navigation-active" aria-current="page">
          Accounts
        </span>

        <button
          type="button"
          disabled={!onOpenPayment || !accounts.some(
            account => account.status === 'ACTIVE'
          )}
          onClick={() => onOpenPayment?.('GMT', accounts)}
        >
          GMT
        </button>

        <button
          type="button"
          disabled={!onOpenPayment || !accounts.some(
            account => account.status === 'ACTIVE'
          )}
          onClick={() => onOpenPayment?.('WIRE', accounts)}
        >
          Wire
        </button>
      </nav>

      <div className="dashboard-content">
        <div className="dashboard-heading">
          <h1>Your accounts</h1>

          <button className="secondary-button" onClick={refresh} disabled={loading}>
            Refresh
          </button>
        </div>

        {accounts.length > 0 && (
          <section className="dashboard-panel">
            <label htmlFor="account-selection">Select account</label>

            <select
              id="account-selection"
              value={selected}
              onChange={(event) => selectAccount(event.target.value)}
            >
              {accounts.map((account) => (
                <option key={account.account_id} value={account.account_id}>
                  {account.currency} account · ••••
                  {account.account_id.slice(-4)}
                </option>
              ))}
            </select>

            {selectedAccount && (
              <p className="account-status">Status: {selectedAccount.status}</p>
            )}
          </section>
        )}

        {loading && (
          <p role="status" className="dashboard-panel">
            Loading account information...
          </p>
        )}

        {error && (
          <p role="alert" className="error-message">
            {error}
          </p>
        )}

        {!loading && !error && accounts.length === 0 && (
          <section className="dashboard-panel">
            <h2>No accounts available</h2>
            <p className="muted">There are no accounts associated with your profile.</p>
          </section>
        )}

        {balance && !loading && !error && (
          <>
            <section className="balance-panel" aria-label="Account balances">
              <p className="balance-label">Available balance</p>

              <p className="available-balance">
                {formatMoney(balance.available_balance, balance.currency)}
              </p>

              <div className="balance-breakdown">
                <div>
                  <p className="balance-label">Posted balance</p>
                  <strong>{formatMoney(balance.posted_balance, balance.currency)}</strong>
                </div>

                <div>
                  <p className="balance-label">Reserved funds</p>
                  <strong>
                    {formatMoney(balance.reserved_balance, balance.currency)}
                  </strong>
                </div>
              </div>
            </section>

            <p className="balance-timestamp">
              As of{' '}
              <time dateTime={balance.as_of}>
                {new Date(balance.as_of).toLocaleString('en-CA', {
                  timeZone: 'UTC',
                  dateStyle: 'medium',
                  timeStyle: 'medium',
                })}{' '}
                UTC
              </time>
            </p>

            <section className="dashboard-panel">
              <h2>Transaction history</h2>

              {postings.length === 0 ? (
                <p className="muted">No posted transactions available.</p>
              ) : (
                <div className="transaction-list">
                  <div className="transaction-heading" aria-hidden="true">
                    <span>Date / Direction</span>
                    <span>Amount</span>
                  </div>

                  {postings.map((posting) => (
                    <article className="transaction-row" key={posting.posting_id}>
                      <div>
                        <strong>
                          {posting.direction === 'DEBIT' ? 'Debit' : 'Credit'}
                        </strong>

                        <time dateTime={posting.posted_at}>
                          {new Date(posting.posted_at).toLocaleDateString('en-CA', {
                            timeZone: 'UTC',
                          })}
                        </time>
                      </div>

                      <span
                        className={
                          posting.direction === 'CREDIT'
                            ? 'credit-amount'
                            : 'debit-amount'
                        }
                      >
                        {posting.direction === 'CREDIT' ? '+' : '−'}
                        {formatMoney(posting.amount, posting.currency)}
                      </span>
                    </article>
                  ))}
                </div>
              )}

              {historyError && (
                <p role="alert" className="error-message">
                  {historyError}
                </p>
              )}

              {cursor && (
                <button
                  className="secondary-button pagination-button"
                  disabled={loadingMore}
                  onClick={loadMore}
                >
                  {loadingMore ? 'Loading transactions...' : 'Load more transactions'}
                </button>
              )}
            </section>
          </>
        )}
      </div>
    </main>
  )
}
