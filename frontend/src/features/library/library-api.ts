import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { apiFetch } from '@/lib/api'

export type Stage = 'idea' | 'recorded' | 'editing' | 'ready' | 'published' | 'archived'
export type Priority = 'low' | 'medium' | 'high' | 'urgent'
export type Platform = 'instagram' | 'youtube' | 'twitter' | 'tiktok' | 'other'

export interface ContentItem {
  id: string
  slug: string | null
  title: string
  source_platform: Platform
  source_kind: string
  source_url: string
  creator_name: string | null
  caption: string | null
  thumbnail_url: string | null
  duration_seconds: number | null
  summary: string | null
  hook: string | null
  stage: Stage
  priority: Priority
  processing: 'pending' | 'running' | 'done' | 'failed' | 'skipped'
  processing_error: string | null
  due_at: string | null
  scheduled_for: string | null
  notes: string | null
  why_saved: string | null
  created_at: string
  updated_at: string
}

interface ListResponse {
  items: ContentItem[]
  next_cursor: string | null
}

export interface LibraryFilters {
  stage?: Stage
  priority?: Priority
  platform?: Platform
  q?: string
}

export function useLibrary(filters: LibraryFilters) {
  const params = new URLSearchParams()
  if (filters.stage) params.set('stages', filters.stage)
  if (filters.priority) params.set('priorities', filters.priority)
  if (filters.platform) params.set('platform', filters.platform)
  if (filters.q?.trim()) params.set('q', filters.q.trim())
  params.set('limit', '60')
  const query = params.toString()

  return useQuery({
    queryKey: ['content', 'list', query],
    queryFn: () => apiFetch<ListResponse>(`/content?${query}`),
    placeholderData: (previous) => previous,
  })
}

export function useStageCounts() {
  return useQuery({
    queryKey: ['content', 'stats'],
    queryFn: () => apiFetch<{ counts: Record<string, number>; total: number }>('/content/stats'),
    staleTime: 30_000,
  })
}

export function useAddContent() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (body: { url: string; priority?: Priority; why_saved?: string }) =>
      apiFetch<ContentItem>('/content', { method: 'POST', body }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['content'] })
    },
  })
}

export function useMoveStage() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, stage }: { id: string; stage: Stage }) =>
      apiFetch<ContentItem>(`/content/${id}/stage`, { method: 'POST', body: { to_stage: stage } }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['content'] }),
  })
}

export function useRecapture() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => apiFetch<ContentItem>(`/content/${id}/capture`, { method: 'POST' }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['content'] }),
  })
}
