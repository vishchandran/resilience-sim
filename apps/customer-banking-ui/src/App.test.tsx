import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import App from './App'
import { SessionManager } from './application/session-manager'
import { AuthenticationError, type AuthenticationPort } from './domain/authentication'

function setup() {
  const authentication: AuthenticationPort = {
    login: vi.fn().mockResolvedValue({
      accessToken: 'synthetic-access-token',
      expiresAt: Date.now() + 900000,
    }),
    refresh: vi.fn(),
    logout: vi.fn().mockResolvedValue(undefined),
  }

  const manager = new SessionManager(authentication)
  const user = userEvent.setup()

  render(
    <App
      sessionManager={manager}
      bankingClient={{
        listAccounts: vi.fn().mockResolvedValue({ accounts: [] }),
        getBalance: vi.fn(),
        getHistory: vi.fn(),
      }}
    />,
  )

  return { authentication, manager, user }
}

async function fillCredentials(user: ReturnType<typeof userEvent.setup>) {
  await user.type(screen.getByLabelText('Username'), 'synthetic-customer')

  await user.type(screen.getByLabelText('Password'), 'synthetic-password')
}

describe('Customer banking login', () => {
  it('renders the customer login screen', () => {
    setup()

    expect(screen.getByRole('heading', { name: 'Welcome back' })).toBeInTheDocument()

    expect(screen.getByLabelText('Password')).toHaveAttribute('type', 'password')
  })

  it('prevents submission with missing credentials', () => {
    setup()

    expect(screen.getByRole('button', { name: 'Sign in' })).toBeDisabled()
  })

  it('authenticates before displaying the account screen', async () => {
    const { authentication, user } = setup()

    await fillCredentials(user)
    await user.click(screen.getByRole('button', { name: 'Sign in' }))

    expect(
      await screen.findByRole('heading', { name: 'Your accounts' }),
    ).toBeInTheDocument()

    expect(authentication.login).toHaveBeenCalledExactlyOnceWith({
      username: 'synthetic-customer',
      password: 'synthetic-password',
    })
  })

  it('displays a generic error for rejected credentials', async () => {
    const { authentication, user } = setup()

    vi.mocked(authentication.login).mockRejectedValue(new AuthenticationError(401))

    await fillCredentials(user)
    await user.click(screen.getByRole('button', { name: 'Sign in' }))

    expect(await screen.findByRole('alert')).toHaveTextContent('Sign-in unsuccessful')

    expect(screen.getByLabelText('Password')).toHaveValue('')
  })

  it('handles authentication capacity rejection', async () => {
    const { authentication, user } = setup()

    vi.mocked(authentication.login).mockRejectedValue(new AuthenticationError(429))

    await fillCredentials(user)
    await user.click(screen.getByRole('button', { name: 'Sign in' }))

    expect(await screen.findByRole('alert')).toHaveTextContent('Too many attempts')
  })

  it('handles CIAM unavailability', async () => {
    const { authentication, user } = setup()

    vi.mocked(authentication.login).mockRejectedValue(new AuthenticationError(503))

    await fillCredentials(user)
    await user.click(screen.getByRole('button', { name: 'Sign in' }))

    expect(await screen.findByRole('alert')).toHaveTextContent('temporarily unavailable')
  })

  it('returns to login and clears access after logout', async () => {
    const { authentication, manager, user } = setup()

    await fillCredentials(user)
    await user.click(screen.getByRole('button', { name: 'Sign in' }))

    await user.click(await screen.findByRole('button', { name: 'Sign out' }))

    expect(
      await screen.findByRole('heading', { name: 'Welcome back' }),
    ).toBeInTheDocument()

    expect(authentication.logout).toHaveBeenCalledTimes(1)
    await expect(manager.getAccessToken()).rejects.toThrow()
  })

  it('does not claim successful remote logout on failure', async () => {
    const { authentication, manager, user } = setup()

    vi.mocked(authentication.logout).mockRejectedValue(new Error('Synthetic outage'))

    await fillCredentials(user)
    await user.click(screen.getByRole('button', { name: 'Sign in' }))

    await user.click(await screen.findByRole('button', { name: 'Sign out' }))

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'server sign-out could not be confirmed',
    )

    await expect(manager.getAccessToken()).rejects.toThrow()
  })
})
