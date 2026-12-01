import { useQuery, useQueryClient, useMutation } from '@tanstack/react-query'
import { Link, useParams } from '@tanstack/react-router'
import { ArrowLeft, ExternalLink, Loader2, RotateCw } from 'lucide-react'
import { apiFetch } from '@/lib/api'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import type { ContentItem, Stage } from '@/features/library/library-api'
import { useMoveStage, useRecapture } from '@/features/library/library-api'
import { formatDate } from '@/lib/utils'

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

const STAGES: Stage[] = ['idea', 'recorded', 'editing', 'ready', 'published']

export function ContentDetailPage() {
  const { itemId } = useParams({ from: '/shell/library/$itemId' })
  const queryClient = useQueryClient()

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

  if (detail.isLoading) {
    return <Loader2 className="h-5 w-5 animate-spin text-muted" aria-label="Loading" />
  }
  if (detail.isError || !detail.data) {
    return <p className="text-[13px] text-muted">That item could not be loaded.</p>
  }

  const item = detail.data
  const tags = item.ai_meta?.tags ?? []
  const missingAccount = accounts.data?.find(
    (account) => !targets.data?.some((target) => target.account_handle === account.handle),
  )

  return (
    <div className="space-y-4">
      <div className="flex items-center gap-2">
        <Link to="/library" className="text-muted hover:text-foreground" aria-label="Back to library">
          <ArrowLeft className="h-4 w-4" aria-hidden />
        </Link>
        <span className="text-[12.5px] text-muted">Library /</span>
        <span className="truncate text-[12.5px]">{item.title}</span>
        <Button
          size="sm"
          variant="outline"
          className="ml-auto"
          onClick={() => recapture.mutate(item.id)}
          disabled={recapture.isPending}
        >
          <RotateCw className="h-3 w-3" aria-hidden />
          Re-scrape
        </Button>
        <a
          href={item.source_url}
          target="_blank"
          rel="noreferrer"
          className="inline-flex h-8 items-center gap-1.5 rounded-lg border border-line bg-panel-2 px-2.5 text-xs"
        >
          <ExternalLink className="h-3 w-3" aria-hidden />
          Original
        </a>
      </div>

      <div className="grid gap-4 lg:grid-cols-[320px_1fr]">
        <div className="space-y-3">
          <div className="overflow-hidden rounded-[var(--radius-card)] border border-line bg-panel">
            <div className="aspect-[4/5] bg-foreground/5">
              {item.thumbnail_url ? (
                <img src={item.thumbnail_url} alt="" className="h-full w-full object-cover" />
              ) : (
                <div className="grid h-full place-items-center text-[12px] text-muted">no thumbnail</div>
              )}
            </div>
          </div>

          <div className="rounded-[var(--radius-card)] border border-line bg-panel p-3">
            <p className="mb-1.5 text-[10px] uppercase tracking-wide text-muted">Stage</p>
            <div className="grid grid-cols-2 gap-1.5">
              {STAGES.map((stage) => (
                <button
                  key={stage}
                  type="button"
                  onClick={() => move.mutate({ id: item.id, stage })}
                  className={`h-8 rounded-lg border text-[11px] capitalize ${
                    item.stage === stage
                      ? 'border-accent/50 bg-accent/15 text-accent-soft'
                      : 'border-line bg-panel-2 text-muted hover:text-foreground'
                  }`}
                >
                  {stage}
                </button>
              ))}
            </div>
            {item.processing === 'failed' ? (
              <p className="mt-2 text-[10.5px] text-red-400">
                Metadata failed: {item.processing_error ?? 'unknown'} — tap Re-scrape.
              </p>
            ) : null}
          </div>

          <div className="rounded-[var(--radius-card)] border border-line bg-panel p-3">
            <p className="mb-1.5 text-[10px] uppercase tracking-wide text-muted">Publish targets</p>
            <div className="space-y-1.5">
              {(targets.data ?? []).map((target) => (
                <div
                  key={target.id}
                  className="flex items-center gap-2 rounded-lg border border-line bg-panel-2 px-2 py-1.5"
                >
                  <span className="text-[10px] uppercase text-muted">{target.account_platform}</span>
                  <span className="text-[11px]">{target.account_handle}</span>
                  <Badge
                    tone={target.state === 'published' ? 'ready' : 'neutral'}
                    className="ml-auto"
                  >
                    {target.state.replace('_', ' ')}
                  </Badge>
                  {target.state !== 'published' ? (
                    <button
                      type="button"
                      onClick={() => markPublished.mutate(target.id)}
                      className="text-[10px] text-accent-soft"
                    >
                      mark posted
                    </button>
                  ) : null}
                </div>
              ))}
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
        </div>

        <div className="space-y-3">
          <div className="rounded-[var(--radius-card)] border border-line bg-panel p-4">
            <div className="flex flex-wrap items-center gap-2 text-[11px] text-muted">
              <span className="capitalize">{item.source_platform}</span>
              {item.creator_name ? <span>· {item.creator_name}</span> : null}
              {item.duration_seconds ? <span>· {item.duration_seconds}s</span> : null}
              <Badge tone="neutral" className="capitalize">
                {item.priority}
              </Badge>
              {item.due_at ? <Badge tone="editing">due {formatDate(item.due_at)}</Badge> : null}
            </div>
            <h1 className="mt-2 text-lg font-semibold tracking-tight">{item.title}</h1>
            {item.why_saved ? (
              <p className="mt-1 text-[12px] text-muted">Why saved: {item.why_saved}</p>
            ) : null}
            {tags.length > 0 ? (
              <div className="mt-2 flex flex-wrap gap-1.5">
                {tags.map((tag) => (
                  <span key={tag} className="rounded-full border border-line px-1.5 py-0.5 text-[10px] text-muted">
                    {tag}
                  </span>
                ))}
              </div>
            ) : null}
          </div>

          <div className="grid gap-3 sm:grid-cols-2">
            {[
              { label: 'Hook', value: item.hook },
              { label: 'Summary', value: item.summary },
            ].map((block) =>
              block.value ? (
                <div key={block.label} className="rounded-[var(--radius-card)] border border-line bg-panel p-3">
                  <p className="mb-1 text-[10px] uppercase tracking-wide text-muted">{block.label}</p>
                  <p className="text-[12.5px] leading-relaxed">{block.value}</p>
                </div>
              ) : null,
            )}
          </div>

          {item.caption ? (
            <div className="rounded-[var(--radius-card)] border border-line bg-panel p-3">
              <p className="mb-1 text-[10px] uppercase tracking-wide text-muted">Original caption</p>
              <p className="whitespace-pre-wrap text-[12px] leading-relaxed text-muted">{item.caption}</p>
            </div>
          ) : null}

          <div className="rounded-[var(--radius-card)] border border-line bg-panel">
            <p className="border-b border-line px-3 py-2 text-[12px] font-medium">History</p>
            <div className="space-y-2 p-3">
              {(item.stage_events ?? []).map((event) => (
                <div key={event.id} className="flex gap-2 text-[11px]">
                  <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-accent" />
                  <span className="text-muted">
                    <span className="text-foreground capitalize">{event.to_stage}</span>
                    {event.from_stage ? ` from ${event.from_stage}` : ' created'} · {event.changed_by} ·{' '}
                    {formatDate(event.created_at)}
                  </span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
