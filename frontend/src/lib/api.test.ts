import { describe, expect, it, vi, beforeEach, afterEach } from 'vitest'
import { ApiError, apiFetch } from '@/lib/api'

const originalFetch = globalThis.fetch

function mockFetch(response: Partial<Response> & { json?: () => unknown; text?: () => string | Promise<string> }) {
  const impl = vi.fn().mockResolvedValue({
    ok: true,
    status: 200,
    text: async () => '',
    ...response,
  })
  globalThis.fetch = impl as unknown as typeof fetch
  return impl
}

describe('apiFetch', () => {
  beforeEach(() => vi.clearAllMocks())
  afterEach(() => {
    globalThis.fetch = originalFetch
  })

  it('reads a JSON body', async () => {
    mockFetch({ status: 200, text: async () => JSON.stringify({ status: 'ok' }) })
    await expect(apiFetch('/health')).resolves.toEqual({ status: 'ok' })
  })

  it('returns undefined for 204', async () => {
    mockFetch({ status: 204, ok: true, text: async () => '' })
    await expect(apiFetch('/auth/logout', { method: 'POST' })).resolves.toBeUndefined()
  })

  it('sends JSON and credentials', async () => {
    const fetchMock = mockFetch({ status: 201, text: async () => '{}' })
    await apiFetch('/content', { method: 'POST', body: { url: 'https://x.com/a' } })

    const [, init] = fetchMock.mock.calls[0]
    expect(init.credentials).toBe('include')
    expect(init.headers['Content-Type']).toBe('application/json')
    expect(init.body).toBe(JSON.stringify({ url: 'https://x.com/a' }))
  })

  it('maps an error envelope to ApiError', async () => {
    mockFetch({
      ok: false,
      status: 409,
      text: async () => JSON.stringify({ detail: { error: { code: 'duplicate', message: 'Already saved' } } }),
    })

    await expect(apiFetch('/content')).rejects.toMatchObject({
      name: 'ApiError',
      status: 409,
      code: 'duplicate',
      message: 'Already saved',
    })
  })

  it('falls back to a generic message when the error has no envelope', async () => {
    mockFetch({ ok: false, status: 500, text: async () => 'boom' })

    await expect(apiFetch('/x')).rejects.toBeInstanceOf(ApiError)
    await expect(apiFetch('/x')).rejects.toMatchObject({ status: 500, code: 'request_failed' })
  })
})
