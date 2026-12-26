import { useState, type FormEvent } from 'react'
import type { Credentials } from '../domain/authentication'

interface LoginScreenProps {
  onLogin: (credentials: Credentials) => Promise<void>
  busy: boolean
  error: string | null
}

export function LoginScreen({ onLogin, busy, error }: LoginScreenProps) {
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()

    if (busy || !username || !password) {
      return
    }

    const credentials = { username, password }
    setPassword('')

    await onLogin(credentials)
  }

  return (
    <main className="login-layout">
      <section className="login-card" aria-labelledby="login-heading">
        <p className="eyebrow">Customer banking</p>
        <h1 id="login-heading">Welcome back</h1>
        <p className="muted">Sign in to access your accounts.</p>

        <form onSubmit={submit} aria-busy={busy}>
          <label htmlFor="username">Username</label>
          <input
            id="username"
            name="username"
            autoComplete="username"
            maxLength={128}
            value={username}
            onChange={(event) => setUsername(event.target.value)}
            disabled={busy}
            required
          />

          <label htmlFor="password">Password</label>
          <input
            id="password"
            name="password"
            type="password"
            autoComplete="current-password"
            maxLength={256}
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            disabled={busy}
            required
          />

          {error && (
            <p className="error-message" role="alert">
              {error}
            </p>
          )}

          <button type="submit" disabled={busy || !username || !password}>
            {busy ? 'Signing in...' : 'Sign in'}
          </button>
        </form>

        <p className="security-note">Protected customer authentication</p>
      </section>
    </main>
  )
}
