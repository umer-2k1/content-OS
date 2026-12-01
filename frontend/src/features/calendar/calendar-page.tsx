import { useMemo, useRef } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import FullCalendar from '@fullcalendar/react'
import dayGridPlugin from '@fullcalendar/daygrid'
import timeGridPlugin from '@fullcalendar/timegrid'
import interactionPlugin from '@fullcalendar/interaction'
import type { EventDropArg } from '@fullcalendar/core'
import type { EventInput } from '@fullcalendar/core'
import { apiFetch } from '@/lib/api'
import type { ContentItem } from '@/features/library/library-api'

type CalKind = 'due' | 'scheduled' | 'published'

interface CalendarResponse {
  from: string
  to: string
  days: Record<string, Array<ContentItem & { calendar_kind: CalKind }>>
}

const STAGE_COLOUR: Record<string, string> = {
  idea: '#71717a',
  recorded: '#3b82f6',
  editing: '#f59e0b',
  ready: '#10b981',
  published: '#8b5cf6',
}

/**
 * FullCalendar handles month/week/day, keyboard navigation and multi-day ranges that a
 * hand-rolled grid gets wrong. We only own the data and the resize/drop writes.
 */
export function CalendarPage() {
  const queryClient = useQueryClient()
  const calendarRef = useRef<FullCalendar | null>(null)

  // Long range so a month view never shows an empty trailing week.
  const range = useMemo(() => {
    const now = new Date()
    const from = new Date(now.getFullYear(), now.getMonth() - 1, 1)
    const to = new Date(now.getFullYear(), now.getMonth() + 2, 0)
    return { from: iso(from), to: iso(to) }
  }, [])

  const calendar = useQuery({
    queryKey: ['calendar', range.from, range.to],
    queryFn: () => apiFetch<CalendarResponse>(`/calendar?from=${range.from}&to=${range.to}`),
  })

  const reschedule = useMutation({
    mutationFn: ({ id, kind, date }: { id: string; kind: CalKind; date: string }) =>
      apiFetch(`/content/${id}`, {
        method: 'PATCH',
        body: kind === 'due' ? { due_at: date } : { scheduled_for: date },
      }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['calendar'] }),
  })

  const events: EventInput[] = useMemo(() => {
    const days = calendar.data?.days ?? {}
    const list: EventInput[] = []
    for (const [day, entries] of Object.entries(days)) {
      for (const entry of entries) {
        list.push({
          id: `${entry.id}:${entry.calendar_kind}`,
          title: entry.title,
          start: entry.due_at ?? entry.scheduled_for ?? `${day}T09:00:00`,
          allDay: true,
          backgroundColor: `${STAGE_COLOUR[entry.stage] ?? '#71717a'}22`,
          borderColor: `${STAGE_COLOUR[entry.stage] ?? '#71717a'}66`,
          textColor: 'var(--foreground)',
          extendedProps: {
            contentId: entry.id,
            kind: entry.calendar_kind,
            priority: entry.priority,
            sourceUrl: entry.source_url,
          },
        })
      }
    }
    return list
  }, [calendar.data])

  const onEventDrop = async (info: EventDropArg) => {
    const { contentId, kind } = info.event.extendedProps as { contentId: string; kind: CalKind }
    try {
      await reschedule.mutateAsync({ id: contentId, kind, date: info.event.startStr })
    } catch {
      info.revert()
    }
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-end gap-3">
        <div>
          <h1 className="t-display">Calendar</h1>
          <p className="t-meta mt-0.5">
            Drag a chip to reschedule. Due dates stay due; scheduled dates stay scheduled.
          </p>
        </div>
        <div className="ml-auto flex gap-3 t-meta">
          <span className="flex items-center gap-1.5">
            <span className="h-2 w-2 rounded-sm bg-stage-idea" /> due
          </span>
          <span className="flex items-center gap-1.5">
            <span className="h-2 w-2 rounded-sm bg-stage-recorded" /> scheduled
          </span>
        </div>
      </div>

      <div className="rounded-[var(--radius-card)] border border-line bg-panel p-2 sm:p-3">
        <FullCalendar
          ref={calendarRef}
          plugins={[dayGridPlugin, timeGridPlugin, interactionPlugin]}
          initialView="dayGridMonth"
          headerToolbar={{
            left: 'prev,next today',
            center: 'title',
            right: 'dayGridMonth,timeGridWeek,timeGridDay',
          }}
          height="auto"
          dayMaxEvents={3}
          firstDay={1}
          nowIndicator
          editable
          eventDurationEditable={false}
          events={events}
          eventDrop={onEventDrop}
          eventClick={(info) => {
            const url = info.event.extendedProps.sourceUrl as string | undefined
            if (url) window.open(url, '_blank', 'noopener')
          }}
          eventTimeFormat={{ hour: 'numeric', minute: '2-digit', meridiem: 'short' }}
          slotLabelFormat={{ hour: 'numeric', minute: '2-digit', meridiem: 'short' }}
          eventDisplay="block"
          dayHeaderFormat={{ weekday: 'short', day: 'numeric' }}
          buttonText={{ today: 'Today', month: 'Month', week: 'Week', day: 'Day' }}
        />
      </div>

      {calendar.isError ? (
        <p className="t-meta text-red-400">Calendar could not load. Check the API.</p>
      ) : null}
    </div>
  )
}

function iso(date: Date): string {
  return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}-${String(date.getDate()).padStart(2, '0')}`
}
