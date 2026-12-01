import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { apiFetch } from '@/lib/api'
import type { ContentItem, Stage } from '@/features/library/library-api'

export const BOARD_STAGES: Stage[] = ['idea', 'recorded', 'editing', 'ready', 'published']

export const STAGE_LABEL: Record<Stage, string> = {
  idea: 'Idea',
  recorded: 'Recorded',
  editing: 'Editing',
  ready: 'Ready',
  published: 'Published',
  archived: 'Archived',
}

interface BoardResponse {
  stages: Record<string, ContentItem[]>
  counts: Record<string, number>
}

export function useBoard() {
  return useQuery({
    queryKey: ['pipeline', 'board'],
    queryFn: () => apiFetch<BoardResponse>('/pipeline'),
  })
}

/**
 * Optimistic move: the card jumps immediately, and a failure puts it back.
 * A kanban that waits for a round trip before showing the move feels broken.
 */
export function useReorder() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ stage, orderedIds }: { stage: Stage; orderedIds: string[] }) =>
      apiFetch<{ updated: number }>("/pipeline/reorder", {
        method: "PUT",
        body: { stage, ordered_ids: orderedIds },
      }),
    onSettled: () => queryClient.invalidateQueries({ queryKey: ["pipeline", "board"] }),
  })
}

export function useBoardMove() {
  const queryClient = useQueryClient()
  const key = ['pipeline', 'board'] as const

  return useMutation({
    mutationFn: ({ id, stage }: { id: string; stage: Stage }) =>
      apiFetch<ContentItem>(`/content/${id}/stage`, { method: 'POST', body: { to_stage: stage } }),

    onMutate: async ({ id, stage }) => {
      await queryClient.cancelQueries({ queryKey: key })
      const previous = queryClient.getQueryData<BoardResponse>(key)
      if (!previous) return { previous }

      const next: BoardResponse = {
        stages: { ...previous.stages },
        counts: { ...previous.counts },
      }
      let moved: ContentItem | undefined
      for (const [stageName, cards] of Object.entries(next.stages)) {
        const found = cards.find((card) => card.id === id)
        if (found) {
          moved = { ...found, stage }
          next.stages[stageName] = cards.filter((card) => card.id !== id)
          next.counts[stageName] = Math.max(0, (next.counts[stageName] ?? 1) - 1)
        }
      }
      if (moved) {
        next.stages[stage] = [moved, ...(next.stages[stage] ?? [])]
        next.counts[stage] = (next.counts[stage] ?? 0) + 1
      }
      queryClient.setQueryData(key, next)
      return { previous }
    },

    onError: (_error, _vars, context) => {
      if (context?.previous) queryClient.setQueryData(key, context.previous)
    },

    onSettled: () => {
      queryClient.invalidateQueries({ queryKey: key })
      queryClient.invalidateQueries({ queryKey: ['content'] })
    },
  })
}
