import {
  BankingError,
  type AccountList,
  type AccountBalance,
  type PostingHistory,
  type BankingPort,
} from '../domain/accounts'
import { isUuid, validateAccountResponse } from './account-validator'

interface AccessTokenProvider {
  getAccessToken(): Promise<string>
}

export class BankingClient implements BankingPort {
  private readonly session: AccessTokenProvider

  constructor(session: AccessTokenProvider) {
    this.session = session
  }

  private async request<T>(
    path: string,
    schema: 'AccountList' | 'Balance' | 'PostingHistory',
  ): Promise<T> {
    if (window.location.protocol !== 'https:') {
      throw new BankingError(0)
    }

    let token: string

    try {
      token = await this.session.getAccessToken()
    } catch {
      throw new BankingError(401)
    }

    const response = await fetch(path, {
      method: 'GET',
      mode: 'same-origin',
      credentials: 'omit',
      cache: 'no-store',
      redirect: 'error',
      signal: AbortSignal.timeout(10000),
      headers: {
        Authorization: `Bearer ${token}`,
        Accept: 'application/json',
      },
    })

    if (response.status !== 200) {
      throw new BankingError(response.status)
    }

    let payload: unknown

    try {
      payload = await response.json()
    } catch {
      throw new BankingError(502)
    }

    if (!validateAccountResponse(schema, payload)) {
      throw new BankingError(502)
    }

    return payload as T
  }

  async listAccounts(): Promise<AccountList> {
    return this.request<AccountList>('/api/v1/accounts', 'AccountList')
  }

  async getBalance(accountId: string): Promise<AccountBalance> {
    if (!isUuid(accountId)) throw new BankingError(422)

    const balance = await this.request<AccountBalance>(
      `/api/v1/accounts/${accountId}/balance`,
      'Balance',
    )

    if (balance.account_id.toLowerCase() !== accountId.toLowerCase()) {
      throw new BankingError(502)
    }

    return balance
  }

  async getHistory(accountId: string, cursor?: string): Promise<PostingHistory> {
    if (!isUuid(accountId)) throw new BankingError(422)

    if (cursor !== undefined && (!cursor || cursor.length > 512)) {
      throw new BankingError(422)
    }

    const query = new URLSearchParams({ limit: '25' })

    if (cursor !== undefined) query.set('cursor', cursor)

    return this.request<PostingHistory>(
      `/api/v1/accounts/${accountId}/transactions?${query}`,
      'PostingHistory',
    )
  }
}
