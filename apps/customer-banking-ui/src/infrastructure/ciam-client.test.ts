import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { CiamClient } from './ciam-client'

const credentials = {
  username: 'synthetic-customer',
  password: 'synthetic-password',
}

const validPayload = {
  access_token: 'synthetic.header.signature',
  token_type: 'Bearer',
  expires_in: 900,
}

function response(payload: unknown, status = 200): Response {
  return new Response(JSON.stringify(payload), {
    status,
    headers: { 'Content-Type': 'application/json' },
  })
}

describe('CIAM HTTP client', () => {
  const fetchMock = vi.fn<typeof fetch>()
  let client: CiamClient

  beforeEach(() => {
    fetchMock.mockReset()

    vi.stubGlobal('fetch', fetchMock)
    vi.stubGlobal('window', {
      location: { protocol: 'https:' },
    })

    client = new CiamClient()
  })

  afterEach(() => {
    vi.unstubAllGlobals()
  })

  it('uses the existing customer login endpoint', async () => {
    fetchMock.mockResolvedValue(response(validPayload))

    const result = await client.login(credentials)

    expect(fetchMock).toHaveBeenCalledExactlyOnceWith(
      '/auth/customer/login',
      expect.objectContaining({
        method: 'POST',
        mode: 'same-origin',
        credentials: 'same-origin',
        cache: 'no-store',
        redirect: 'error',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(credentials),
      }),
    )

    expect(result.accessToken).toBe(validPayload.access_token)
    expect(result.expiresAt).toBeGreaterThan(Date.now())
  })

  it('rejects authentication over plaintext HTTP', async () => {
    vi.stubGlobal('window', {
      location: { protocol: 'http:' },
    })

    await expect(client.login(credentials)).rejects.toMatchObject({
      status: 0,
    })

    expect(fetchMock).not.toHaveBeenCalled()
  })

  it('refreshes without exposing the refresh credential', async () => {
    fetchMock.mockResolvedValue(response(validPayload))

    await client.refresh()

    expect(fetchMock).toHaveBeenCalledExactlyOnceWith(
      '/auth/customer/refresh',
      expect.objectContaining({
        method: 'POST',
        credentials: 'same-origin',
        body: undefined,
      }),
    )
  })

  it('uses the existing logout endpoint', async () => {
    fetchMock.mockResolvedValue(new Response(null, { status: 204 }))

    await client.logout()

    expect(fetchMock).toHaveBeenCalledExactlyOnceWith(
      '/auth/customer/logout',
      expect.objectContaining({
        method: 'POST',
        credentials: 'same-origin',
        body: undefined,
      }),
    )
  })

  it.each([401, 403, 422, 429, 503])(
    'propagates HTTP %i without retrying',
    async (status) => {
      fetchMock.mockResolvedValue(response({}, status))

      await expect(client.login(credentials)).rejects.toMatchObject({
        status,
      })

      expect(fetchMock).toHaveBeenCalledTimes(1)
    },
  )

  it.each([
    null,
    {},
    { ...validPayload, access_token: '' },
    { ...validPayload, access_token: 'invalid token' },
    { ...validPayload, access_token: 'x'.repeat(8193) },
    { ...validPayload, token_type: 'Basic' },
    { ...validPayload, expires_in: 0 },
    { ...validPayload, expires_in: -1 },
    { ...validPayload, expires_in: 901 },
    { ...validPayload, expires_in: 1.5 },
    { ...validPayload, expires_in: '900' },
  ])('rejects malformed authentication payload %#', async (payload) => {
    fetchMock.mockResolvedValue(response(payload))

    await expect(client.login(credentials)).rejects.toMatchObject({
      status: 502,
    })
  })

  it('does not retry a failed network request', async () => {
    fetchMock.mockRejectedValue(new TypeError('Network unavailable'))

    await expect(client.login(credentials)).rejects.toThrow()

    expect(fetchMock).toHaveBeenCalledTimes(1)
  })

  it('rejects unexpected successful logout responses', async () => {
    fetchMock.mockResolvedValue(response({}))

    await expect(client.logout()).rejects.toMatchObject({
      status: 502,
    })
  })
})
