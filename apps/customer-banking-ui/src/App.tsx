import { useCallback, useMemo, useRef, useState } from 'react'
import { SessionManager } from './application/session-manager'
import { CiamClient } from './infrastructure/ciam-client'
import { AuthenticationError, type Credentials } from './domain/authentication'
import { LoginScreen } from './presentation/LoginScreen'
import { BankingClient } from './infrastructure/banking-client'
import type { Account, BankingPort } from './domain/accounts'
import type { PaymentKind, PaymentPort } from './domain/payments'
import { PaymentJourney } from './application/payment-journey'
import { PaymentClient } from './infrastructure/payment-client'
import { PaymentJourneyScreen } from './presentation/PaymentJourneyScreen'
import { AccountDashboard } from './presentation/AccountDashboard'
import './App.css'

const defaultSession = new SessionManager(new CiamClient())

interface AppProps {
  sessionManager?: SessionManager
  bankingClient?: BankingPort
  paymentClient?: PaymentPort
  paymentsEnabled?: boolean
}

function authenticationMessage(error: unknown): string {
  if (error instanceof AuthenticationError) {
    if (error.status === 401) {
      return 'Sign-in unsuccessful. Check your credentials.'
    }

    if (error.status === 429) {
      return 'Too many attempts. Please wait before trying again.'
    }

    if (error.status === 0) {
      return 'A secure HTTPS connection is required.'
    }

    if (error.status === 403) {
      return 'The authentication request was rejected.'
    }
  }

  return 'Authentication is temporarily unavailable. Please try again.'
}

function App({
  sessionManager = defaultSession,
  bankingClient,
  paymentClient,
  paymentsEnabled = false,
}: AppProps) {
  const banking = useMemo(
    () => bankingClient ?? new BankingClient(sessionManager),
    [bankingClient, sessionManager],
  )
  const payments = useMemo(
    () => paymentClient ?? new PaymentClient(sessionManager),
    [paymentClient, sessionManager],
  )

  const [sessionRevision, setSessionRevision] = useState(0)

  const journey = useMemo(
    () => {
      // A distinct journey is created for each authenticated session.
      void sessionRevision
      return new PaymentJourney(payments)
    },
    [payments, sessionRevision],
  )

  const [paymentKind, setPaymentKind] = useState<PaymentKind | null>(null)
  const [paymentAccounts, setPaymentAccounts] = useState<Account[]>([])

  const [authenticated, setAuthenticated] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const operationInProgress = useRef(false)

  function openPayment(kind: PaymentKind, accounts: Account[]) {
    if (!paymentsEnabled || !authenticated) return

    const state = journey.getSnapshot()

    if (
      state.phase === 'submitting' ||
      state.phase === 'uncertain' ||
      state.statusBusy
    ) return

    if (state.phase === 'accepted') {
      if (!journey.startNewPayment()) return
    } else if (!journey.edit()) {
      return
    }

    setPaymentAccounts(accounts.map(account => ({ ...account })))
    setPaymentKind(kind)
  }

  function backToAccounts() {
    const state = journey.getSnapshot()

    if (
      state.phase === 'submitting' ||
      state.phase === 'uncertain' ||
      state.statusBusy
    ) return

    if (state.phase === 'accepted') {
      if (!journey.startNewPayment()) return
    } else if (!journey.edit()) {
      return
    }

    setPaymentKind(null)
    setPaymentAccounts([])
  }

  const sessionExpired = useCallback(() => {
    setPaymentKind(null)
    setPaymentAccounts([])
    setSessionRevision(previous => previous + 1)
    setAuthenticated(false)
    setError('Your session has expired. Please sign in again.')
    void sessionManager.logout().catch(() => undefined)
  }, [sessionManager])

  async function login(credentials: Credentials) {
    if (operationInProgress.current) return

    operationInProgress.current = true
    setBusy(true)
    setError(null)

    try {
      await sessionManager.login(credentials)
      setPaymentKind(null)
      setPaymentAccounts([])
      setSessionRevision(previous => previous + 1)
      setAuthenticated(true)
    } catch (failure) {
      setAuthenticated(false)
      setError(authenticationMessage(failure))
    } finally {
      operationInProgress.current = false
      setBusy(false)
    }
  }

  async function logout() {
    const state = journey.getSnapshot()

    if (operationInProgress.current) return

    if (
      state.phase === 'submitting' ||
      state.phase === 'uncertain'
    ) {
      const proceed = window.confirm(
        'A payment outcome remains unresolved. Signing out will clear ' +
        'this session’s recovery information. Do not submit the same ' +
        'payment again until its outcome has been reconciled. ' +
        'Continue signing out?'
      )

      if (!proceed) return
    }

    setPaymentKind(null)
    setPaymentAccounts([])
    setSessionRevision(previous => previous + 1)

    operationInProgress.current = true
    setBusy(true)
    setError(null)
    setAuthenticated(false)

    try {
      await sessionManager.logout()
    } catch {
      setError('Local access cleared, but server sign-out could not be confirmed.')
    } finally {
      operationInProgress.current = false
      setBusy(false)
    }
  }

  return (
    <div className="banking-shell">
      <header className="banking-header">
        <div className="brand">
          <span className="brand-mark" aria-hidden="true">
            RB
          </span>
          <div>
            <strong>Resilience Banking</strong>
            <span className="brand-subtitle">Customer banking portal</span>
          </div>
        </div>

        {authenticated && (
          <button className="secondary-button" onClick={logout} disabled={busy}>
            Sign out
          </button>
        )}
      </header>

      {authenticated ? (
        paymentKind ? (
          <PaymentJourneyScreen
            key={paymentKind}
            kind={paymentKind}
            journey={journey}
            accounts={paymentAccounts}
            onBack={backToAccounts}
          />
        ) : (
          <AccountDashboard
            banking={banking}
            onSessionExpired={sessionExpired}
            onOpenPayment={paymentsEnabled ? openPayment : undefined}
          />
        )
      ) : (
        <LoginScreen onLogin={login} busy={busy} error={error} />
      )}

      <footer>Enterprise Resilience Simulation · Synthetic banking environment</footer>
    </div>
  )
}

export default App
