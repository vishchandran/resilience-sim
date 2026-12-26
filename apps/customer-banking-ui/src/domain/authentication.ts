export interface Credentials {
  username: string
  password: string
}

export interface AccessSession {
  accessToken: string
  expiresAt: number
}

export interface AuthenticationPort {
  login(credentials: Credentials): Promise<AccessSession>
  refresh(): Promise<AccessSession>
  logout(): Promise<void>
}

export class AuthenticationError extends Error {
  readonly status: number

  constructor(status: number) {
    super('Authentication request unsuccessful')
    this.name = 'AuthenticationError'
    this.status = status
  }
}
