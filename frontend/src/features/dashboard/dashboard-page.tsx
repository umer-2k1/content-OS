import { useQuery } from '@tanstack/react-query'
import { AlarmClock, CalendarClock, Layers, Send, TriangleAlert } from 'lucide-react'
import { apiFetch } from '@/lib/api'
import { Card, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Link } from '@tanstack/react-router'
import type { ContentItem } from '@/features/library/library-api'
import { useStageCounts } from '@/features/library/library-api'

const ORDER: Array<{ key: string; label: string; tone: string }> = [
  { key: 'idea', label: 'Idea', tone: 'bg-stage-idea' },
  { key: 'recorded', label: 'Recorded', tone: 'bg-stage-recorded' },
  { key: 'editing', label: 'Editing', tone: 'bg-stage-editing' },
  { key: 'ready', label: 'Ready', tone: 'bg-stage-ready' },
  { key: 'published', label: 'Published', tone: 'bg-stage-published' },
]

function localDate(offsetDays = 0): string {
  const date = new Date()
  date.setDate(date.getDate() + offsetDays)
  return date.toISOString().slice(0, 10)
}

export function DashboardPage() {
  const counts = useStageCounts()

  const today = useQuery({
    queryKey: ['calendar', 'today'],
    queryFn: () =>
      apiFetch<{ days: Record<string, Array<ContentItem & { calendar_kind: string }>> }>(
        `/calendar?from=${localDate()}&to=${localDate()}`,
      ),
  })

  const recent = useQuery({
    queryKey: ['content', 'recent'],
    queryFn: () => apiFetch<{ items: ContentItem[] }>('/content?limit=4'),
  })

  const total = counts.data?.total ?? 0
  const stageCounts = counts.data?.counts ?? {}
  const dueToday = Object.values(today.data?.days ?? {}).flat().filter((item) => item.calendar_kind === 'due')
  const overdue = dueToday.filter((item) => item.due_at && new Date(item.due_at) < new Date())
  const published = stageCounts.published ?? 0

  const stats = [
    { label: 'In pipeline', value: String(total), icon: Layers, hint: 'everything saved' },
    { label: 'Due today', value: String(dueToday.length), icon: AlarmClock, hint: 'deadlines' },
    { label: 'Overdue', value: String(overdue.length), icon: TriangleAlert, hint: 'past due' },
    { label: 'Published', value: String(published), icon: Send, hint: 'all time' },
  ]

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-end gap-3">
        <div>
          <h1 className="text-xl font-semibold tracking-tight">Dashboard</h1>
          <p className="mt-0.5 text-[13px] text-muted">
            {new Date().toLocaleDateString('en-GB', { weekday: 'long', day: 'numeric', month: 'long' })}
          </p>
        </div>
        <div className="ml-auto">
          <Badge tone={total === 0 ? 'neutral' : 'ready'}>
            {total === 0 ? 'empty pipeline' : `${total} items tracked`}
          </Badge>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-3 xl:grid-cols-4">
        {stats.map((stat) => (
          <Card key={stat.label} className="p-4">
            <div className="mb-2 flex items-center gap-2 text-[11px] text-muted">
              <stat.icon className="h-3.5 w-3.5" aria-hidden />
              {stat.label}
            </div>
            <div className="text-2xl font-semibold">{stat.value}</div>
            <div className="mt-1 text-[11px] text-muted">{stat.hint}</div>
          </Card>
        ))}
      </div>

      <div className="grid gap-4 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle>Latest captures</CardTitle>
            <Link to="/library" className="ml-auto text-[11px] text-muted hover:text-foreground">
              Open library
            </Link>
          </CardHeader>
          <div className="divide-y divide-line">
            {(recent.data?.items ?? []).length === 0 ? (
              <p className="p-6 text-center text-[13px] text-muted">
                Nothing saved yet. Send a reel to your Telegram bot.
              </p>
            ) : (
              recent.data?.items.map((item) => (
                <Link
                  key={item.id}
                  to="/library/$itemId"
                  params={{ itemId: item.id }}
                  className="flex items-center gap-3 px-4 py-3 hover:bg-foreground/5"
                >
                  <div className="h-14 w-10 shrink-0 overflow-hidden rounded bg-foreground/5">
                    {item.thumbnail_url ? (
                      <img src={item.thumbnail_url} alt="" className="h-full w-full object-cover" />
                    ) : null}
                  </div>
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-[13px]">{item.title}</p>
                    <p className="mt-0.5 text-[11px] text-muted">
                      {item.creator_name ?? item.source_platform} · {item.stage}
                    </p>
                  </div>
                  <Badge tone={item.priority === 'urgent' ? 'urgent' : 'neutral'}>
                    {item.priority}
                  </Badge>
                </Link>
              ))
            )}
          </div>
        </Card>

        <Card className="p-4">
          <div className="mb-3 flex items-center">
            <CardTitle>By stage</CardTitle>
            <CalendarClock className="ml-auto h-3.5 w-3.5 text-muted" aria-hidden />
          </div>
          <div className="space-y-2.5">
            {ORDER.map((stage) => {
              const value = stageCounts[stage.key] ?? 0
              const pct = total > 0 ? Math.round((value / total) * 100) : 0
              return (
                <div key={stage.key}>
                  <div className="mb-1 flex justify-between text-[11px]">
                    <span className="text-muted">{stage.label}</span>
                    <span>{value}</span>
                  </div>
                  <div className="h-1.5 rounded-full bg-foreground/5">
                    <div className={`h-full rounded-full ${stage.tone}`} style={{ width: `${pct}%` }} />
                  </div>
                </div>
              )
            })}
          </div>
        </Card>
      </div>
    </div>
  )
}
