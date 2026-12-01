import { useMemo, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Link, useParams } from '@tanstack/react-router'
import {
  ArrowLeft,
  CalendarDays,
  Check,
  ChevronDown,
  ExternalLink,
  Instagram,
  Loader2,
  RotateCw,
  Users,
  Youtube,
} from 'lucide-react'
import { apiFetch } from '@/lib/api'
import { useBreadcrumbLabel } from '@/components/app-shell'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import type { ContentItem, Stage } from '@/features/library/library-api'
import { useMoveStage, useRecapture } from '@/features/library/library-api'
import { cn, formatDate } from '@/lib/utils'

interface StageEvent {
  id: string
  from_stage: Stage | null
  to_stage: Stage
  changed_by: string
  reason: string | null
  created_at: string
}

interface Detail extends ContentItem {
  stage_events: StageEvent[]
  ai_meta: { tags?: string[]; content_type?: string; model?: string } | null
}

interface Account {
  id: string
  platform: string
  handle: string
}

interface Target {
  id: string
  state: 'not_uploaded' | 'scheduled' | 'published'
  published_at: string | null
  published_url: string | null
  account_platform: string
  account_handle: string
}

const STAGES: Array<{ value: Stage; label: string; hint: string; dot: string }> = [
  { value: 'idea', label: 'Idea', hint: 'saved, not shot', dot: 'bg-stage-idea' },
  { value: 'recorded', label: 'Recorded', hint: 'footage exists', dot: 'bg-stage-recorded' },
  { value: 'editing', label: 'Editing', hint: 'on the timeline', dot: 'bg-stage-editing' },
  { value: 'ready', label: 'Ready', hint: 'edited, not posted', dot: 'bg-stage-ready' },
  { value: 'published', label: 'Published', hint: 'live somewhere', dot: 'bg-stage-published' },
]

const PRIORITY_TONE = {
  low: 'neutral',
  medium: 'accent',
  high: 'editing',
  urgent: 'urgent',
} as const

export function ContentDetailPage() {
  const { itemId } = useParams({ from: '/shell/library/$itemId' })
  const queryClient = useQueryClient()
  const [captionOpen, setCaptionOpen] = useState(false)

  const detail = useQuery({
    queryKey: ['content', 'detail', itemId],
    queryFn: () => apiFetch<Detail>(`/content/${itemId}`),
  })

  const accounts = useQuery({ queryKey: ['accounts'], queryFn: () => apiFetch<Account[]>('/accounts') })

  const targets = useQuery({
    queryKey: ['content', 'targets', itemId],
    queryFn: () => apiFetch<Target[]>(`/content/${itemId}/targets`),
  })

  const move = useMoveStage()
  const recapture = useRecapture()

  const attach = useMutation({
    mutationFn: (accountId: string) =>
      apiFetch<Target>(`/content/${itemId}/targets`, {
        method: 'POST',
        body: { social_account_id: accountId },
      }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['content', 'targets', itemId] }),
  })

  const markPublished = useMutation({
    mutationFn: (targetId: string) =>
      apiFetch<Target>(`/targets/${targetId}`, { method: 'PATCH', body: { state: 'published' } }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['content', 'targets', itemId] }),
  })

  const item = detail.data
  useBreadcrumbLabel(item?.slug ?? item?.title ?? null)
  const tags = useMemo(() => item?.ai_meta?.tags ?? [], [item])
  const missingAccount = accounts.data?.find(
    (account) => !targets.data?.some((target) => target.account_handle === account.handle),
  )

  if (detail.isLoading) {
    return <Loader2 className="h-5 w-5 animate-spin text-muted" aria-label="Loading" />
  }
  if (detail.isError || !item) {
    return <p className="t-meta">That item could not be loaded.</p>
  }

  const stageIndex = STAGES.findIndex((stage) => stage.value === item.stage)

  return (
    <div className="space-y-4">
      <div className="flex items-center gap-2">
        <Link
          to="/library"
          className="grid h-7 w-7 place-items-center rounded-md border border-line text-muted hover:text-foreground"
          aria-label="Back to library"
        >
          <ArrowLeft className="h-3.5 w-3.5" aria-hidden />
        </Link>
        <span className="t-meta">Library</span>
        <span className="text-muted">/</span>
        <span className="truncate t-meta">{item.slug ?? 'item'}</span>
        <div className="ml-auto flex gap-1.5">
          <Button size="sm" variant="outline" onClick={() => recapture.mutate(item.id)}>
            <RotateCw className="h-3 w-3" aria-hidden />
            Re-scrape
          </Button>
          <a
            href={item.source_url}
            target="_blank"
            rel="noreferrer"
            className="inline-flex h-8 items-center gap-1.5 rounded-lg border border-line bg-panel-2 px-2.5 text-xs hover:bg-foreground/5"
          >
            <ExternalLink className="h-3 w-3" aria-hidden />
            Original
          </a>
        </div>
      </div>

      <div className="grid gap-4 lg:grid-cols-[300px_minmax(0,1fr)]">
        {/* ── left rail ─────────────────────────────────────────────────────── */}
        <aside className="space-y-3 lg:sticky lg:top-4 lg:self-start">
          <div className="overflow-hidden rounded-[var(--radius-card)] border border-line bg-panel">
            <div className="aspect-[4/5] bg-foreground/5">
              {item.thumbnail_url ? (
                <img src={item.thumbnail_url} alt="" className="h-full w-full object-cover" />
              ) : (
                <div className="grid h-full place-items-center t-meta">no thumbnail</div>
              )}
            </div>
            <div className="flex items-center gap-2 border-t border-line px-3 py-2">
              <span className="t-meta capitalize">{item.source_platform}</span>
              {item.duration_seconds ? (
                <span className="t-num text-[11px] text-muted">
                  {Math.floor(item.duration_seconds / 60)}:
                  {String(item.duration_seconds % 60).padStart(2, '0')}
                </span>
              ) : null}
              <Badge tone={PRIORITY_TONE[item.priority]} className="ml-auto capitalize">
                {item.priority}
              </Badge>
            </div>
          </div>

          {/* stage: a real progress control, not five loose buttons */}
          <div className="rounded-[var(--radius-card)] border border-line bg-panel p-3">
            <div className="mb-2 flex items-center">
              <p className="t-label">Stage</p>
              <span className="t-meta ml-auto">
                {stageIndex + 1} of {STAGES.length}
              </span>
            </div>

            <div className="mb-2.5 flex gap-1" aria-hidden>
              {STAGES.map((stage, index) => (
                <span
                  key={stage.value}
                  className={cn(
                    'h-1 flex-1 rounded-full transition-colors',
                    index <= stageIndex ? stage.dot : 'bg-foreground/10',
                  )}
                />
              ))}
            </div>

            <div role="radiogroup" aria-label="Content stage" className="space-y-1">
              {STAGES.map((stage, index) => {
                const active = stage.value === item.stage
                return (
                  <button
                    key={stage.value}
                    role="radio"
                    aria-checked={active}
                    type="button"
                    onClick={() => move.mutate({ id: item.id, stage: stage.value })}
                    className={cn(
                      'flex w-full items-center gap-2 rounded-lg px-2 py-1.5 text-left transition-colors',
                      active ? 'bg-foreground/8' : 'hover:bg-foreground/5',
                    )}
                  >
                    <span
                      className={cn(
                        'grid h-4 w-4 place-items-center rounded-full border',
                        active ? 'border-transparent' : 'border-line',
                      )}
                    >
                      {active ? (
                        <span className={cn('h-2 w-2 rounded-full', stage.dot)} />
                      ) : index < stageIndex ? (
                        <Check className="h-2.5 w-2.5 text-muted" aria-hidden />
                      ) : null}
                    </span>
                    <span className={cn('text-[12px]', active ? 'font-medium' : 'text-muted')}>
                      {stage.label}
                    </span>
                    <span className="ml-auto text-[10px] text-muted/80">{stage.hint}</span>
                  </button>
                )
              })}
            </div>

            {item.processing === 'failed' ? (
              <p className="mt-2 rounded-md border border-red-500/25 bg-red-500/10 px-2 py-1.5 text-[10.5px] text-red-400">
                {item.processing_error ?? 'Metadata failed'} — tap Re-scrape.
              </p>
            ) : null}
          </div>

          <div className="rounded-[var(--radius-card)] border border-line bg-panel p-3">
            <p className="t-label mb-2">Publish targets</p>
            <div className="space-y-1.5">
              {(targets.data ?? []).map((target) => {
                const Icon = target.account_platform === 'youtube' ? Youtube : Instagram
                return (
                  <div
                    key={target.id}
                    className="flex items-center gap-2 rounded-lg border border-line bg-panel-2 px-2 py-1.5"
                  >
                    <Icon className="h-3.5 w-3.5 shrink-0 text-muted" aria-hidden />
                    <div className="min-w-0">
                      <p className="truncate text-[11.5px]">{target.account_handle}</p>
                      <p className="text-[10px] capitalize text-muted">
                        {target.state.replace('_', ' ')}
                        {target.state === 'published' && target.published_at
                          ? ` · ${formatDate(target.published_at)}`
                          : ''}
                      </p>
                    </div>
                    {target.state === 'published' ? (
                      <Check className="ml-auto h-3.5 w-3.5 text-stage-ready" aria-hidden />
                    ) : (
                      <button
                        type="button"
                        onClick={() => markPublished.mutate(target.id)}
                        className="ml-auto rounded border border-line px-1.5 py-0.5 text-[10px] text-muted hover:text-foreground"
                      >
                        mark posted
                      </button>
                    )}
                  </div>
                )
              })}
              {missingAccount ? (
                <button
                  type="button"
                  onClick={() => attach.mutate(missingAccount.id)}
                  className="w-full rounded-lg border border-dashed border-line py-1.5 text-[10.5px] text-muted hover:text-foreground"
                >
                  + add {missingAccount.platform} {missingAccount.handle}
                </button>
              ) : null}
            </div>
          </div>
        </aside>

        {/* ── main column ───────────────────────────────────────────────────── */}
        <div className="min-w-0 space-y-3">
          <div className="rounded-[var(--radius-card)] border border-line bg-panel p-4">
            <div className="flex flex-wrap items-center gap-2">
              <Badge tone="neutral" className="capitalize">
                {item.stage}
              </Badge>
              <Badge tone={PRIORITY_TONE[item.priority]} className="capitalize">
                {item.priority}
              </Badge>
              {item.due_at ? (
                <span className="flex items-center gap-1 t-meta">
                  <CalendarDays className="h-3 w-3" aria-hidden />
                  due {formatDate(item.due_at)}
                </span>
              ) : null}
              {item.creator_name ? (
                <span className="flex items-center gap-1 t-meta">
                  <Users className="h-3 w-3" aria-hidden />
                  {item.creator_name}
                </span>
              ) : null}
            </div>

            <h1 className="mt-2 text-[19px] font-semibold leading-snug tracking-[-0.018em]">
              {item.title}
            </h1>

            {item.why_saved ? (
              <p className="mt-1.5 text-[12.5px] text-muted">
                <span className="text-foreground/70">Why saved:</span> {item.why_saved}
              </p>
            ) : null}

            {tags.length > 0 ? (
              <div className="mt-2.5 flex flex-wrap gap-1.5">
                {tags.map((tag) => (
                  <span
                    key={tag}
                    className="rounded-full border border-line bg-foreground/5 px-2 py-0.5 text-[10.5px] text-muted"
                  >
                    {tag}
                  </span>
                ))}
              </div>
            ) : null}
          </div>

          <div className="grid items-start gap-3 sm:grid-cols-2">
            {[
              { label: 'Hook', value: item.hook },
              { label: 'Summary', value: item.summary },
            ].map((block) =>
              block.value ? (
                <div
                  key={block.label}
                  className="rounded-[var(--radius-card)] border border-line bg-panel p-3"
                >
                  <p className="t-label mb-1">{block.label}</p>
                  <p className="text-[12.5px] leading-relaxed">{block.value}</p>
                </div>
              ) : null,
            )}
          </div>

          {item.caption ? (
            <div className="rounded-[var(--radius-card)] border border-line bg-panel p-3">
              <div className="mb-1.5 flex items-center">
                <p className="t-label">Original caption</p>
                <button
                  type="button"
                  onClick={() => setCaptionOpen((open) => !open)}
                  className="ml-auto flex items-center gap-1 text-[10.5px] text-muted hover:text-foreground"
                >
                  {captionOpen ? 'less' : 'more'}
                  <ChevronDown
                    className={cn('h-3 w-3 transition-transform', captionOpen && 'rotate-180')}
                    aria-hidden
                  />
                </button>
              </div>
              <p
                className={cn(
                  'whitespace-pre-wrap text-[12.5px] leading-relaxed text-muted',
                  !captionOpen && 'line-clamp-4',
                )}
              >
                {item.caption}
              </p>
            </div>
          ) : null}

          <div className="rounded-[var(--radius-card)] border border-line bg-panel">
            <div className="flex items-center border-b border-line px-3 py-2">
              <p className="t-card">History</p>
              <span className="t-meta ml-auto">{item.stage_events.length} events</span>
            </div>
            <ol className="relative space-y-3 p-3 pl-6">
              <span className="absolute left-[15px] top-4 bottom-4 w-px bg-line" aria-hidden />
              {item.stage_events.map((event) => (
                <li key={event.id} className="relative flex items-start gap-2">
                  <span className="absolute -left-[15px] top-1 grid h-2.5 w-2.5 place-items-center rounded-full bg-accent ring-4 ring-panel" />
                  <div className="min-w-0">
                    <p className="text-[12px]">
                      <span className="capitalize">{event.to_stage}</span>
                      {event.from_stage ? (
                        <span className="text-muted"> from {event.from_stage}</span>
                      ) : (
                        <span className="text-muted"> created</span>
                      )}
                    </p>
                    <p className="t-meta">
                      by {event.changed_by} · {formatDate(event.created_at)}
                    </p>
                  </div>
                </li>
              ))}
            </ol>
          </div>
        </div>
      </div>
    </div>
  )
}
