const BASE_URL = import.meta.env.VITE_API_BASE_URL ?? '/api/v1'

export class ApiError extends Error {
  constructor(
    readonly status: number,
    readonly code: string,
    message: string,
  ) {
    super(message)
    this.name = 'ApiError'
  }
}

type RequestOptions = Omit<RequestInit, 'body'> & { body?: unknown }

/**
 * Single fetch wrapper. Cookies carry the session, so every request is credentialed.
 * Errors are normalised to ApiError so callers never parse raw responses.
 */
export async function apiFetch<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { body, headers, ...rest } = options

  const response = await fetch(`${BASE_URL}${path}`, {
    ...rest,
    credentials: 'include',
    headers: {
      ...(body !== undefined ? { 'Content-Type': 'application/json' } : {}),
      ...headers,
    },
    body: body !== undefined ? JSON.stringify(body) : undefined,
  })

  if (response.status === 204) return undefined as T

  const text = await response.text()
  const payload = text ? safeJson(text) : null

  if (!response.ok) {
    // FastAPI wraps HTTPException payloads in `detail`; accept both shapes so a
    // hand-raised response and a validation error read the same to the UI
    const error = payload?.detail?.error ?? payload?.error ?? {}
    throw new ApiError(
      response.status,
      error.code ?? 'request_failed',
      error.message ?? `Request failed with ${response.status}`,
    )
  }

  return payload as T
}

function safeJson(text: string): any {
  try {
    return JSON.parse(text)
  } catch {
    return null
  }
}
