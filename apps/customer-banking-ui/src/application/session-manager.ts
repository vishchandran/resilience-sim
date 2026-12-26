import type {
  AccessSession,
  AuthenticationPort,
  Credentials,
} from '../domain/authentication'

export class SessionManager {
  private session: AccessSession | null = null
  private pendingRefresh: Promise<AccessSession> | null = null
  private generation = 0
  private busy = false

  private readonly authentication: AuthenticationPort

  constructor(authentication: AuthenticationPort) {
    this.authentication = authentication
  }

  async login(credentials: Credentials): Promise<void> {
    if (this.busy || this.pendingRefresh) {
      throw new Error('Authentication operation in progress')
    }

    this.busy = true
    this.session = null
    const generation = ++this.generation

    try {
      const session = await this.authentication.login(credentials)

      if (generation !== this.generation) {
        throw new Error('Authentication operation superseded')
      }

      this.session = session
    } finally {
      this.busy = false
    }
  }

  async getAccessToken(): Promise<string> {
    if (this.busy || !this.session) {
      throw new Error('Authentication required')
    }

    if (this.session.expiresAt > Date.now() + 30000) {
      return this.session.accessToken
    }

    return (await this.refresh()).accessToken
  }

  private refresh(): Promise<AccessSession> {
    if (this.pendingRefresh) {
      return this.pendingRefresh
    }

    const generation = this.generation

    this.pendingRefresh = this.authentication
      .refresh()
      .then((session) => {
        if (generation !== this.generation) {
          throw new Error('Authentication operation superseded')
        }

        this.session = session
        return session
      })
      .catch((error: unknown) => {
        if (generation === this.generation) {
          this.session = null
        }

        throw error
      })
      .finally(() => {
        this.pendingRefresh = null
      })

    return this.pendingRefresh
  }

  async logout(): Promise<void> {
    if (this.busy) {
      throw new Error('Authentication operation in progress')
    }

    this.busy = true
    this.generation++
    this.session = null

    try {
      if (this.pendingRefresh) {
        await this.pendingRefresh.catch(() => undefined)
      }

      await this.authentication.logout()
    } finally {
      this.busy = false
    }
  }
}
