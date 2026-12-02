import { useQuery } from '@tanstack/react-query'
import { AlarmClock, Layers, Send, TrendingUp } from 'lucide-react'
import { apiFetch } from '@/lib/api'
import { Badge } from '@/components/ui/badge'
import { cn } from '@/lib/utils'

interface Week {
  week_start: string
  captured: number
  published: number
}

interface AnalyticsResponse {
  totals: { items: number; published: number; overdue: number; stalled: number; with_ai: number }
  by_stage: Record<string, number>
  by_platform: Record<string, number>
  by_priority: Record<string, number>
  published_by_platform: Record<string, number>
  weekly: Week[]
  top_creators: Array<{ name: string; count: number }>
}

const STAGE_DOT: Record<string, string> = {
  idea: 'bg-stage-idea',
  recorded: 'bg-stage-recorded',
  editing: 'bg-stage-editing',
  ready: 'bg-stage-ready',
  published: 'bg-stage-published',
  archived: 'bg-stage-idea',
}

export function AnalyticsPage() {
  const analytics = useQuery({
    queryKey: ['analytics'],
    queryFn: () => apiFetch<AnalyticsResponse>('/analytics?weeks=8'),
  })

  const data = analytics.data
  const weekly = data?.weekly ?? []
  const peak = Math.max(1, ...weekly.map((week) => Math.max(week.captured, week.published)))

  const kpis = [
    { label: 'Saved', value: data?.totals.items ?? 0, icon: Layers, hint: 'all references' },
    { label: 'Published', value: data?.totals.published ?? 0, icon: Send, hint: 'all time' },
    { label: 'Overdue', value: data?.totals.overdue ?? 0, icon: AlarmClock, hint: 'past the deadline' },
    { label: 'Stalled 7d+', value: data?.totals.stalled ?? 0, icon: TrendingUp, hint: 'recorded or editing' },
  ]

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-end gap-3">
        <div>
          <h1 className="t-display">Analytics</h1>
          <p className="t-meta mt-0.5">
            Capture rate, publishing rate and where the pipeline is stuck.
          </p>
        </div>
        {data ? (
          <Badge tone="neutral" className="ml-auto">
            {data.totals.with_ai} cards enriched by AI
          </Badge>
        ) : null}
      </div>

      <div className="grid grid-cols-2 gap-3 xl:grid-cols-4">
        {kpis.map((kpi) => (
          <div key={kpi.label} className="rounded-[var(--radius-card)] border border-line bg-panel p-4">
            <div className="mb-2 flex items-center gap-2 t-meta">
              <kpi.icon className="h-3.5 w-3.5" aria-hidden />
              {kpi.label}
            </div>
            <div className="t-num text-2xl font-semibold">{kpi.value}</div>
            <div className="t-meta mt-1">{kpi.hint}</div>
          </div>
        ))}
      </div>

      <div className="grid gap-4 lg:grid-cols-3">
        {/* weekly activity */}
        <div className="rounded-[var(--radius-card)] border border-line bg-panel p-4 lg:col-span-2">
          <div className="mb-4 flex items-center">
            <p className="t-card">Last 8 weeks</p>
            <div className="ml-auto flex items-center gap-3 t-meta">
              <span className="flex items-center gap-1.5">
                <span className="h-2 w-2 rounded-sm bg-accent" /> captured
              </span>
              <span className="flex items-center gap-1.5">
                <span className="h-2 w-2 rounded-sm bg-stage-ready" /> published
              </span>
            </div>
          </div>

          <div className="flex h-40 items-end gap-2">
            {weekly.map((week) => (
              <div key={week.week_start} className="group flex flex-1 flex-col items-center gap-1">
                <div className="flex h-32 w-full items-end justify-center gap-1">
                  <div
                    className="w-2.5 rounded-t bg-accent/80 transition-all group-hover:bg-accent"
                    style={{ height: `${Math.max(2, (week.captured / peak) * 100)}%` }}
                    title={`${week.captured} captured`}
                  />
                  <div
                    className="w-2.5 rounded-t bg-stage-ready/80 transition-all group-hover:bg-stage-ready"
                    style={{ height: `${Math.max(2, (week.published / peak) * 100)}%` }}
                    title={`${week.published} published`}
                  />
                </div>
                <span className="t-num text-[9.5px] text-muted">
                  {week.week_start.slice(5).replace('-', '/')}
                </span>
              </div>
            ))}
          </div>
        </div>

        {/* where things sit */}
        <div className="rounded-[var(--radius-card)] border border-line bg-panel p-4">
          <p className="t-card mb-3">By stage</p>
          <div className="space-y-2">
            {Object.entries(data?.by_stage ?? {})
              .filter(([stage]) => stage !== 'archived')
              .map(([stage, count]) => {
                const total = data?.totals.items || 1
                return (
                  <div key={stage}>
                    <div className="mb-1 flex items-center gap-2 text-[11px]">
                      <span className={cn('h-1.5 w-1.5 rounded-full', STAGE_DOT[stage] ?? 'bg-line')} />
                      <span className="capitalize text-muted">{stage}</span>
                      <span className="t-num ml-auto">{count}</span>
                    </div>
                    <div className="h-1 rounded-full bg-foreground/5">
                      <div
                        className={cn('h-full rounded-full', STAGE_DOT[stage] ?? 'bg-line')}
                        style={{ width: `${(count / total) * 100}%` }}
                      />
                    </div>
                  </div>
                )
              })}
          </div>
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        <div className="rounded-[var(--radius-card)] border border-line bg-panel p-4">
          <p className="t-card mb-3">Sources</p>
          {Object.keys(data?.by_platform ?? {}).length === 0 ? (
            <p className="t-meta">Nothing captured yet.</p>
          ) : (
            <div className="space-y-2">
              {Object.entries(data?.by_platform ?? {}).map(([platform, count]) => (
                <div key={platform} className="flex items-center gap-2 text-[12px]">
                  <span className="capitalize text-muted">{platform}</span>
                  <span className="t-num ml-auto">{count}</span>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="rounded-[var(--radius-card)] border border-line bg-panel p-4">
          <p className="t-card mb-3">Most saved creators</p>
          {(data?.top_creators ?? []).length === 0 ? (
            <p className="t-meta">No creators recognised yet.</p>
          ) : (
            <div className="space-y-2">
              {data?.top_creators.map((creator, index) => (
                <div key={creator.name} className="flex items-center gap-2 text-[12px]">
                  <span className="t-num w-4 text-[10px] text-muted">{index + 1}</span>
                  <span className="truncate">{creator.name}</span>
                  <span className="t-num ml-auto text-muted">{creator.count}</span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
