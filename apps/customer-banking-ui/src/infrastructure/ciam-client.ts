import {
  AuthenticationError,
  type AccessSession,
  type AuthenticationPort,
  type Credentials,
} from '../domain/authentication'

function parseSession(payload: unknown): AccessSession {
  if (typeof payload !== 'object' || payload === null) {
    throw new AuthenticationError(502)
  }

  const data = payload as Record<string, unknown>

  if (
    typeof data.access_token !== 'string' ||
    data.access_token.length > 8192 ||
    !/^[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+$/.test(data.access_token) ||
    data.token_type !== 'Bearer' ||
    typeof data.expires_in !== 'number' ||
    !Number.isInteger(data.expires_in) ||
    data.expires_in <= 0 ||
    data.expires_in > 900
  ) {
    throw new AuthenticationError(502)
  }

  return {
    accessToken: data.access_token,
    expiresAt: Date.now() + data.expires_in * 1000,
  }
}

export class CiamClient implements AuthenticationPort {
  private async request(
    operation: 'login' | 'refresh' | 'logout',
    credentials?: Credentials,
  ): Promise<Response> {
    if (window.location.protocol !== 'https:') {
      throw new AuthenticationError(0)
    }

    const response = await fetch(`/auth/customer/${operation}`, {
      method: 'POST',
      mode: 'same-origin',
      credentials: 'same-origin',
      cache: 'no-store',
      redirect: 'error',
      signal: AbortSignal.timeout(10000),
      headers: credentials ? { 'Content-Type': 'application/json' } : undefined,
      body: credentials ? JSON.stringify(credentials) : undefined,
    })

    if (!response.ok) {
      throw new AuthenticationError(response.status)
    }

    return response
  }

  async login(credentials: Credentials): Promise<AccessSession> {
    const response = await this.request('login', credentials)
    return parseSession(await response.json())
  }

  async refresh(): Promise<AccessSession> {
    const response = await this.request('refresh')
    return parseSession(await response.json())
  }

  async logout(): Promise<void> {
    const response = await this.request('logout')

    if (response.status !== 204) {
      throw new AuthenticationError(502)
    }
  }
}
