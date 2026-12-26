import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { BankingClient } from './banking-client'
import { validateAccountResponse } from './account-validator'

const accountId = '11111111-1111-4111-8111-111111111111'
const otherAccountId = '22222222-2222-4222-8222-222222222222'
const journalId = '33333333-3333-4333-8333-333333333333'

const account = {
  account_id: accountId,
  currency: 'CAD',
  status: 'ACTIVE',
}

const balance = {
  account_id: accountId,
  currency: 'CAD',
  posted_balance: '1250.7500',
  reserved_balance: '100.2500',
  available_balance: '1150.5000',
  as_of: '2026-12-25T12:00:00Z',
}

const posting = {
  posting_id: 'synthetic-posting-001',
  journal_id: journalId,
  transaction_id: null,
  direction: 'DEBIT',
  amount: '100.2500',
  currency: 'CAD',
  posted_at: '2026-12-25T11:00:00Z',
}

function response(payload: unknown, status = 200): Response {
  return new Response(JSON.stringify(payload), {
    status,
    headers: { 'Content-Type': 'application/json' },
  })
}

describe('Banking API HTTP client', () => {
  const fetchMock = vi.fn<typeof fetch>()
  const getAccessToken = vi.fn<() => Promise<string>>()

  let client: BankingClient

  beforeEach(() => {
    fetchMock.mockReset()
    getAccessToken.mockReset()
    getAccessToken.mockResolvedValue('synthetic-access-token')

    vi.stubGlobal('fetch', fetchMock)
    vi.stubGlobal('window', {
      location: { protocol: 'https:' },
    })

    client = new BankingClient({ getAccessToken })
  })

  afterEach(() => {
    vi.unstubAllGlobals()
  })

  it('retrieves accounts using the existing gateway endpoint', async () => {
    fetchMock.mockResolvedValue(response({ accounts: [account] }))

    expect(await client.listAccounts()).toEqual({
      accounts: [account],
    })

    expect(fetchMock).toHaveBeenCalledExactlyOnceWith(
      '/api/v1/accounts',
      expect.objectContaining({
        method: 'GET',
        mode: 'same-origin',
        credentials: 'omit',
        cache: 'no-store',
        redirect: 'error',
        headers: {
          Authorization: 'Bearer synthetic-access-token',
          Accept: 'application/json',
        },
      }),
    )
  })

  it('accepts an empty account list', async () => {
    fetchMock.mockResolvedValue(response({ accounts: [] }))

    expect(await client.listAccounts()).toEqual({ accounts: [] })
  })

  it('rejects banking requests over plaintext HTTP', async () => {
    vi.stubGlobal('window', {
      location: { protocol: 'http:' },
    })

    await expect(client.listAccounts()).rejects.toMatchObject({
      status: 0,
    })

    expect(fetchMock).not.toHaveBeenCalled()
    expect(getAccessToken).not.toHaveBeenCalled()
  })

  it('does not send requests without an authenticated session', async () => {
    getAccessToken.mockRejectedValue(new Error('Authentication required'))

    await expect(client.listAccounts()).rejects.toThrow()

    expect(fetchMock).not.toHaveBeenCalled()
  })

  it('retrieves account balance without modifying decimal precision', async () => {
    fetchMock.mockResolvedValue(response(balance))

    const result = await client.getBalance(accountId)

    expect(result).toEqual(balance)
    expect(result.posted_balance).toBe('1250.7500')
    expect(result.reserved_balance).toBe('100.2500')
    expect(result.available_balance).toBe('1150.5000')

    expect(fetchMock).toHaveBeenCalledWith(
      `/api/v1/accounts/${accountId}/balance`,
      expect.anything(),
    )
  })

  it('preserves large monetary values as exact strings', async () => {
    const preciseBalance = {
      ...balance,
      posted_balance: '9999999999999999.9999',
      reserved_balance: '0.0000',
      available_balance: '9999999999999999.9999',
    }

    fetchMock.mockResolvedValue(response(preciseBalance))

    expect(await client.getBalance(accountId)).toEqual(preciseBalance)
  })

  it('rejects a balance belonging to a different account', async () => {
    fetchMock.mockResolvedValue(response({ ...balance, account_id: otherAccountId }))

    await expect(client.getBalance(accountId)).rejects.toMatchObject({
      status: 502,
    })
  })

  it.each(['invalid-account', '../accounts', 'account?override=true', ''])(
    'rejects invalid account identifier %#',
    async (id) => {
      await expect(client.getBalance(id)).rejects.toMatchObject({
        status: 422,
      })

      await expect(client.getHistory(id)).rejects.toMatchObject({
        status: 422,
      })

      expect(fetchMock).not.toHaveBeenCalled()
    },
  )

  it('retrieves posting history using the contractual page size', async () => {
    const history = {
      postings: [posting],
      next_cursor: null,
    }

    fetchMock.mockResolvedValue(response(history))

    expect(await client.getHistory(accountId)).toEqual(history)

    expect(fetchMock).toHaveBeenCalledWith(
      `/api/v1/accounts/${accountId}/transactions?limit=25`,
      expect.anything(),
    )
  })

  it('preserves the opaque pagination cursor', async () => {
    const cursor = 'opaque-cursor+/='

    fetchMock.mockResolvedValue(response({ postings: [], next_cursor: null }))

    await client.getHistory(accountId, cursor)

    const path = fetchMock.mock.calls[0][0] as string
    const url = new URL(path, 'https://customer.test')

    expect(url.searchParams.get('cursor')).toBe(cursor)
    expect(url.searchParams.get('limit')).toBe('25')
  })

  it.each(['', 'x'.repeat(513)])(
    'rejects an invalid pagination cursor %#',
    async (cursor) => {
      await expect(client.getHistory(accountId, cursor)).rejects.toMatchObject({
        status: 422,
      })

      expect(fetchMock).not.toHaveBeenCalled()
    },
  )

  it.each([400, 401, 403, 404, 422, 429, 500, 503, 504])(
    'propagates HTTP %i without automatic retry',
    async (status) => {
      fetchMock.mockResolvedValue(response({}, status))

      await expect(client.listAccounts()).rejects.toMatchObject({
        status,
      })

      expect(fetchMock).toHaveBeenCalledTimes(1)
    },
  )

  it('rejects malformed JSON responses', async () => {
    fetchMock.mockResolvedValue(new Response('invalid-json', { status: 200 }))

    await expect(client.listAccounts()).rejects.toMatchObject({
      status: 502,
    })
  })

  it('rejects an invalid account response', async () => {
    fetchMock.mockResolvedValue(
      response({ accounts: [{ ...account, status: 'UNKNOWN' }] }),
    )

    await expect(client.listAccounts()).rejects.toMatchObject({
      status: 502,
    })
  })

  it('does not retry a failed network request', async () => {
    fetchMock.mockRejectedValue(new TypeError('Network unavailable'))

    await expect(client.listAccounts()).rejects.toThrow()

    expect(fetchMock).toHaveBeenCalledTimes(1)
  })
})

describe('Banking response contract validation', () => {
  it.each(['ACTIVE', 'BLOCKED', 'CLOSED'])(
    'accepts contractual account status %s',
    (status) => {
      expect(
        validateAccountResponse('AccountList', {
          accounts: [{ ...account, status }],
        }),
      ).toBe(true)
    },
  )

  it.each([
    null,
    {},
    { accounts: null },
    { accounts: [{ ...account, currency: 'cad' }] },
    { accounts: [{ ...account, account_id: 'invalid' }] },
    { accounts: [{ ...account, status: 'UNKNOWN' }] },
  ])('rejects malformed account list %#', (payload) => {
    expect(validateAccountResponse('AccountList', payload)).toBe(false)
  })

  it('accepts an exact decimal balance response', () => {
    expect(validateAccountResponse('Balance', balance)).toBe(true)
  })

  it.each([
    { ...balance, posted_balance: 1250.75 },
    { ...balance, posted_balance: '1e3' },
    { ...balance, reserved_balance: '-100.2500' },
    { ...balance, currency: 'INVALID' },
    { ...balance, as_of: 'invalid-date' },
    { ...balance, account_id: 'invalid' },
    { ...balance, available_balance: null },
  ])('rejects malformed balance response %#', (payload) => {
    expect(validateAccountResponse('Balance', payload)).toBe(false)
  })

  it('accepts posting history with a nullable cursor', () => {
    expect(
      validateAccountResponse('PostingHistory', {
        postings: [posting],
        next_cursor: null,
      }),
    ).toBe(true)
  })

  it('accepts posting history with a continuation cursor', () => {
    expect(
      validateAccountResponse('PostingHistory', {
        postings: [posting],
        next_cursor: 'synthetic-next-page',
      }),
    ).toBe(true)
  })

  it.each([
    { ...posting, direction: 'UNKNOWN' },
    { ...posting, amount: '-100.2500' },
    { ...posting, amount: '0.0000' },
    { ...posting, amount: 100.25 },
    { ...posting, currency: 'cad' },
    { ...posting, posted_at: 'invalid-date' },
    { ...posting, posting_id: undefined },
    { ...posting, journal_id: 'invalid' },
  ])('rejects malformed posting %#', (item) => {
    expect(
      validateAccountResponse('PostingHistory', {
        postings: [item],
        next_cursor: null,
      }),
    ).toBe(false)
  })

  it('accepts empty posting history', () => {
    expect(
      validateAccountResponse('PostingHistory', {
        postings: [],
        next_cursor: null,
      }),
    ).toBe(true)
  })
})
