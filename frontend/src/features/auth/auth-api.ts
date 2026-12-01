import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { apiFetch, ApiError } from '@/lib/api'

export interface SessionInfo {
  id: string
  device_label: string | null
  ip_address: string | null
  created_at: string
  last_seen_at: string | null
  expires_at: string
  is_current: boolean
}

export interface MeResponse {
  user: {
    id: string
    email: string | null
    display_name: string | null
    timezone: string
  }
  sessions: SessionInfo[]
}

export const meQueryKey = ['auth', 'me'] as const

export function useMe() {
  return useQuery({
    queryKey: meQueryKey,
    queryFn: () => apiFetch<MeResponse>('/auth/me'),
    retry: false,
    staleTime: 60_000,
  })
}

export function useLogin() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (pin: string) => apiFetch<void>('/auth/pin', { method: 'POST', body: { pin } }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: meQueryKey }),
  })
}

export function useLogout() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: () => apiFetch<void>('/auth/logout', { method: 'POST' }),
    onSettled: () => queryClient.clear(),
  })
}

export function useRevokeSession() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => apiFetch<void>(`/auth/sessions/${id}`, { method: 'DELETE' }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: meQueryKey }),
  })
}

/** True only for a 401 — a network error must not bounce the owner to /login. */
export function isUnauthorized(error: unknown): boolean {
  return error instanceof ApiError && error.status === 401
}
