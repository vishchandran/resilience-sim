import { beforeEach, describe, expect, it, vi } from 'vitest'
import { SessionManager } from './session-manager'
import type { AccessSession, AuthenticationPort } from '../domain/authentication'

const credentials = {
  username: 'synthetic-customer',
  password: 'synthetic-password',
}

function session(token = 'synthetic-access-token'): AccessSession {
  return {
    accessToken: token,
    expiresAt: Date.now() + 900000,
  }
}

describe('Customer session management', () => {
  let authentication: AuthenticationPort
  let manager: SessionManager

  beforeEach(() => {
    authentication = {
      login: vi.fn().mockResolvedValue(session()),
      refresh: vi.fn().mockResolvedValue(session('replacement-token')),
      logout: vi.fn().mockResolvedValue(undefined),
    }

    manager = new SessionManager(authentication)
  })

  it('rejects unauthenticated access', async () => {
    await expect(manager.getAccessToken()).rejects.toThrow()
  })

  it('authenticates using the supplied credentials', async () => {
    await manager.login(credentials)

    expect(authentication.login).toHaveBeenCalledExactlyOnceWith(credentials)

    expect(await manager.getAccessToken()).toBe('synthetic-access-token')
  })

  it('reuses a valid access token without refreshing', async () => {
    await manager.login(credentials)

    await manager.getAccessToken()
    await manager.getAccessToken()

    expect(authentication.refresh).not.toHaveBeenCalled()
  })

  it('rejects access following failed authentication', async () => {
    vi.mocked(authentication.login).mockRejectedValue(
      new Error('Authentication rejected'),
    )

    await expect(manager.login(credentials)).rejects.toThrow()
    await expect(manager.getAccessToken()).rejects.toThrow()
  })

  it('refreshes a token approaching expiry', async () => {
    vi.mocked(authentication.login).mockResolvedValue({
      accessToken: 'expiring-token',
      expiresAt: Date.now() + 10000,
    })

    await manager.login(credentials)

    expect(await manager.getAccessToken()).toBe('replacement-token')
    expect(authentication.refresh).toHaveBeenCalledTimes(1)
  })

  it('refreshes an expired access token', async () => {
    vi.mocked(authentication.login).mockResolvedValue({
      accessToken: 'expired-token',
      expiresAt: Date.now() - 1000,
    })

    await manager.login(credentials)

    expect(await manager.getAccessToken()).toBe('replacement-token')
  })

  it('consolidates concurrent refresh requests', async () => {
    vi.mocked(authentication.login).mockResolvedValue({
      accessToken: 'expired-token',
      expiresAt: Date.now() - 1000,
    })

    await manager.login(credentials)

    const tokens = await Promise.all(
      Array.from({ length: 10 }, () => manager.getAccessToken()),
    )

    expect(tokens).toEqual(Array(10).fill('replacement-token'))
    expect(authentication.refresh).toHaveBeenCalledTimes(1)
  })

  it('clears the session when refresh fails', async () => {
    vi.mocked(authentication.login).mockResolvedValue({
      accessToken: 'expired-token',
      expiresAt: Date.now() - 1000,
    })

    vi.mocked(authentication.refresh).mockRejectedValue(new Error('Refresh rejected'))

    await manager.login(credentials)

    await expect(manager.getAccessToken()).rejects.toThrow()
    await expect(manager.getAccessToken()).rejects.toThrow()

    expect(authentication.refresh).toHaveBeenCalledTimes(1)
  })

  it('clears local access following logout', async () => {
    await manager.login(credentials)
    await manager.logout()

    expect(authentication.logout).toHaveBeenCalledTimes(1)
    await expect(manager.getAccessToken()).rejects.toThrow()
  })

  it('clears local access even when remote logout fails', async () => {
    vi.mocked(authentication.logout).mockRejectedValue(new Error('CIAM unavailable'))

    await manager.login(credentials)

    await expect(manager.logout()).rejects.toThrow()
    await expect(manager.getAccessToken()).rejects.toThrow()
  })

  it('rejects concurrent login operations', async () => {
    const first = manager.login(credentials)

    await expect(manager.login(credentials)).rejects.toThrow()

    await first
    expect(authentication.login).toHaveBeenCalledTimes(1)
  })

  it('does not restore access after logout supersedes refresh', async () => {
    vi.mocked(authentication.login).mockResolvedValue({
      accessToken: 'expired-token',
      expiresAt: Date.now() - 1000,
    })

    let resolveRefresh!: (value: AccessSession) => void

    vi.mocked(authentication.refresh).mockReturnValue(
      new Promise((resolve) => {
        resolveRefresh = resolve
      }),
    )

    await manager.login(credentials)

    const refresh = manager.getAccessToken()
    const rejected = expect(refresh).rejects.toThrow()
    const logout = manager.logout()

    resolveRefresh(session('late-token'))

    await rejected
    await logout

    await expect(manager.getAccessToken()).rejects.toThrow()
    expect(authentication.logout).toHaveBeenCalledTimes(1)
  })
})
