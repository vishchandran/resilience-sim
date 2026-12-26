import { useCallback, useMemo, useRef, useState } from 'react'
import { SessionManager } from './application/session-manager'
import { CiamClient } from './infrastructure/ciam-client'
import { AuthenticationError, type Credentials } from './domain/authentication'
import { LoginScreen } from './presentation/LoginScreen'
import { BankingClient } from './infrastructure/banking-client'
import type { BankingPort } from './domain/accounts'
import { AccountDashboard } from './presentation/AccountDashboard'
import './App.css'

const defaultSession = new SessionManager(new CiamClient())

interface AppProps {
  sessionManager?: SessionManager
  bankingClient?: BankingPort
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

function App({ sessionManager = defaultSession, bankingClient }: AppProps) {
  const banking = useMemo(
    () => bankingClient ?? new BankingClient(sessionManager),
    [bankingClient, sessionManager],
  )
  const [authenticated, setAuthenticated] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const operationInProgress = useRef(false)

  const sessionExpired = useCallback(() => {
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
    if (operationInProgress.current) return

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
        <AccountDashboard banking={banking} onSessionExpired={sessionExpired} />
      ) : (
        <LoginScreen onLogin={login} busy={busy} error={error} />
      )}

      <footer>Enterprise Resilience Simulation · Synthetic banking environment</footer>
    </div>
  )
}

export default App
