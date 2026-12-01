import { useQuery } from '@tanstack/react-query'
import { AlarmClock, Layers, Send, TriangleAlert } from 'lucide-react'
import { apiFetch } from '@/lib/api'
import { Card, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'

interface HealthResponse {
  status: 'ok'
  env: string
  version: string
}

const stages = [
  { key: 'idea', label: 'Idea', count: 0, tone: 'bg-stage-idea' },
  { key: 'recorded', label: 'Recorded', count: 0, tone: 'bg-stage-recorded' },
  { key: 'editing', label: 'Editing', count: 0, tone: 'bg-stage-editing' },
  { key: 'ready', label: 'Ready', count: 0, tone: 'bg-stage-ready' },
  { key: 'published', label: 'Published', count: 0, tone: 'bg-stage-published' },
] as const

const stats = [
  { label: 'In pipeline', value: '0', icon: Layers, hint: 'nothing captured yet' },
  { label: 'Due today', value: '0', icon: AlarmClock, hint: 'no deadlines' },
  { label: 'Overdue', value: '0', icon: TriangleAlert, hint: 'all clear' },
  { label: 'Published', value: '0', icon: Send, hint: 'this month' },
] as const

export function DashboardPage() {
  const health = useQuery({
    queryKey: ['health'],
    queryFn: () => apiFetch<HealthResponse>('/health'),
    retry: false,
  })

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-end gap-3">
        <div>
          <h1 className="text-xl font-semibold tracking-tight">Dashboard</h1>
          <p className="mt-0.5 text-[13px] text-muted">
            Capture is the only thing that matters yet — the pipeline fills itself.
          </p>
        </div>
        <div className="ml-auto">
          {health.isSuccess ? (
            <Badge tone="ready">API {health.data.version} · {health.data.env}</Badge>
          ) : health.isError ? (
            <Badge tone="urgent">API unreachable</Badge>
          ) : (
            <Badge tone="neutral">checking API…</Badge>
          )}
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
            <CardTitle>Needs attention</CardTitle>
          </CardHeader>
          <div className="p-6 text-center text-[13px] text-muted">
            Nothing here yet. Send an Instagram reel to your Telegram bot and it lands as a card.
          </div>
        </Card>

        <Card className="p-4">
          <CardTitle className="mb-3">By stage</CardTitle>
          <div className="space-y-2.5">
            {stages.map((stage) => (
              <div key={stage.key}>
                <div className="mb-1 flex justify-between text-[11px]">
                  <span className="text-muted">{stage.label}</span>
                  <span>{stage.count}</span>
                </div>
                <div className="h-1.5 rounded-full bg-foreground/5">
                  <div className={`h-full w-0 rounded-full ${stage.tone}`} />
                </div>
              </div>
            ))}
          </div>
        </Card>
      </div>
    </div>
  )
}
