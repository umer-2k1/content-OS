import { useMemo, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { ChevronLeft, ChevronRight } from 'lucide-react'
import { apiFetch } from '@/lib/api'
import type { ContentItem } from '@/features/library/library-api'
import { cn } from '@/lib/utils'

type CalKind = 'due' | 'scheduled'

interface CalendarResponse {
  from: string
  to: string
  days: Record<string, Array<ContentItem & { calendar_kind: CalKind }>>
}

function startOfMonth(date: Date): Date {
  return new Date(date.getFullYear(), date.getMonth(), 1)
}

function addMonths(date: Date, months: number): Date {
  return new Date(date.getFullYear(), date.getMonth() + months, 1)
}

function iso(date: Date): string {
  return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}-${String(date.getDate()).padStart(2, '0')}`
}

export function CalendarPage() {
  const [cursor, setCursor] = useState(() => startOfMonth(new Date()))
  const queryClient = useQueryClient()
  const [dragging, setDragging] = useState<{ id: string; kind: CalKind } | null>(null)

  /** Dropping a chip on another day reschedules it. Due dates stay due dates. */
  const reschedule = useMutation({
    mutationFn: ({ id, kind, day }: { id: string; kind: CalKind; day: string }) =>
      apiFetch(`/content/${id}`, {
        method: 'PATCH',
        body: kind === 'due' ? { due_at: `${day}T18:00:00Z` } : { scheduled_for: `${day}T18:00:00Z` },
      }),
    onSettled: () => queryClient.invalidateQueries({ queryKey: ['calendar'] }),
  })

  const from = iso(cursor)
  const to = iso(new Date(cursor.getFullYear(), cursor.getMonth() + 1, 0))

  const calendar = useQuery({
    queryKey: ['calendar', from],
    queryFn: () => apiFetch<CalendarResponse>(`/calendar?from=${from}&to=${to}`),
  })

  const grid = useMemo(() => buildGrid(cursor), [cursor])
  const days = calendar.data?.days ?? {}

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-3">
        <h1 className="text-xl font-semibold tracking-tight">Calendar</h1>
        <div className="flex items-center gap-1">
          <button
            type="button"
            aria-label="Previous month"
            onClick={() => setCursor((date) => addMonths(date, -1))}
            className="grid h-7 w-7 place-items-center rounded-md border border-line bg-panel-2"
          >
            <ChevronLeft className="h-3.5 w-3.5" aria-hidden />
          </button>
          <button
            type="button"
            aria-label="Next month"
            onClick={() => setCursor((date) => addMonths(date, 1))}
            className="grid h-7 w-7 place-items-center rounded-md border border-line bg-panel-2"
          >
            <ChevronRight className="h-3.5 w-3.5" aria-hidden />
          </button>
        </div>
        <span className="text-[13px] font-medium">
          {cursor.toLocaleDateString('en-GB', { month: 'long', year: 'numeric' })}
        </span>
        <button
          type="button"
          onClick={() => setCursor(startOfMonth(new Date()))}
          className="h-7 rounded-md border border-line bg-panel-2 px-2 text-[11px] text-muted"
        >
          Today
        </button>
        <div className="ml-auto flex gap-3 text-[10px] text-muted">
          <span className="flex items-center gap-1.5">
            <span className="h-2 w-2 rounded-sm bg-stage-idea" /> due
          </span>
          <span className="flex items-center gap-1.5">
            <span className="h-2 w-2 rounded-sm bg-stage-recorded" /> scheduled
          </span>
        </div>
      </div>

      <div className="overflow-hidden rounded-[var(--radius-card)] border border-line">
        <div className="grid grid-cols-7 bg-panel">
          {['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'].map((label) => (
            <div key={label} className="px-2 py-1.5 text-[10px] text-muted">
              {label}
            </div>
          ))}
        </div>
        <div className="grid grid-cols-7 gap-px bg-line">
          {grid.map((day) => {
            const key = iso(day.date)
            const entries = days[key] ?? []
            return (
              <div
                key={key}
                onDragOver={(event) => event.preventDefault()}
                onDrop={() => {
                  if (dragging) {
                    reschedule.mutate({ id: dragging.id, kind: dragging.kind, day: key })
                    setDragging(null)
                  }
                }}
                className={cn(
                  'min-h-[92px] bg-panel p-1.5',
                  !day.inMonth && 'bg-panel-2/30 text-muted/40',
                  day.isToday && 'ring-1 ring-inset ring-accent/40',
                )}
              >
                <div className="mb-1 text-[10px] text-muted">{day.date.getDate()}</div>
                <div className="space-y-1">
                  {entries.slice(0, 3).map((entry) => (
                    <a
                      key={`${entry.id}-${entry.calendar_kind}`}
                      href={entry.source_url}
                      target="_blank"
                      rel="noreferrer"
                      draggable
                      onDragStart={() => setDragging({ id: entry.id, kind: entry.calendar_kind })}
                      title={`${entry.title} — drag to move`}
                      className={cn(
                        'block truncate rounded border px-1 py-0.5 text-[9.5px]',
                        entry.calendar_kind === 'due'
                          ? 'border-stage-idea/30 bg-stage-idea/15 text-foreground/80'
                          : 'border-stage-recorded/30 bg-stage-recorded/15 text-stage-recorded',
                      )}
                    >
                      {entry.title}
                    </a>
                  ))}
                  {entries.length > 3 ? (
                    <span className="block text-[9px] text-muted">+{entries.length - 3} more</span>
                  ) : null}
                </div>
              </div>
            )
          })}
        </div>
      </div>
    </div>
  )
}

function buildGrid(monthStart: Date): Array<{ date: Date; inMonth: boolean; isToday: boolean }> {
  const first = new Date(monthStart)
  const weekday = (first.getDay() + 6) % 7 // Monday-first
  const start = new Date(first)
  start.setDate(first.getDate() - weekday)

  const today = new Date()
  return Array.from({ length: 42 }).map((_, index) => {
    const date = new Date(start)
    date.setDate(start.getDate() + index)
    return {
      date,
      inMonth: date.getMonth() === monthFirstMonth(monthStart),
      isToday:
        date.getDate() === today.getDate() &&
        date.getMonth() === today.getMonth() &&
        date.getFullYear() === today.getFullYear(),
    }
  })
}

function monthFirstMonth(monthStart: Date): number {
  return monthStart.getMonth()
}
