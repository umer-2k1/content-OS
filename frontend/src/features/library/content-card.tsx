import { Link } from '@tanstack/react-router'
import { Instagram, Play, Twitter, Youtube } from 'lucide-react'
import { Badge } from '@/components/ui/badge'
import { cn } from '@/lib/utils'
import type { ContentItem, Platform, Priority, Stage } from './library-api'

const stageTone: Record<Stage, 'neutral' | 'recorded' | 'editing' | 'ready' | 'published'> = {
  idea: 'neutral',
  recorded: 'recorded',
  editing: 'editing',
  ready: 'ready',
  published: 'published',
  archived: 'neutral',
}

const priorityTone: Record<Priority, 'neutral' | 'accent' | 'editing' | 'urgent'> = {
  low: 'neutral',
  medium: 'accent',
  high: 'editing',
  urgent: 'urgent',
}

const platformIcon: Record<Platform, React.ComponentType<{ className?: string }>> = {
  instagram: Instagram,
  youtube: Youtube,
  twitter: Twitter,
  tiktok: Play,
  other: Play,
}

export function ContentCard({ item }: { item: ContentItem }) {
  const Icon = platformIcon[item.source_platform]
  const failed = item.processing === 'failed'

  return (
    <article className="group overflow-hidden rounded-[var(--radius-card)] border border-line bg-panel transition-colors hover:border-foreground/20">
      <Link
        to="/library/$itemId"
        params={{ itemId: item.id }}
        aria-label={`Open ${item.title}`}
        className="relative block aspect-[4/5] overflow-hidden bg-foreground/5"
      >
        {item.thumbnail_url ? (
          <img
            src={item.thumbnail_url}
            alt=""
            loading="lazy"
            className="h-full w-full object-cover transition-transform duration-300 group-hover:scale-[1.03]"
          />
        ) : (
          <span className="grid h-full place-items-center">
            <Play className="h-6 w-6 text-muted" aria-hidden />
          </span>
        )}
        <span className="absolute left-2 top-2 flex items-center gap-1 rounded bg-black/60 px-1.5 py-0.5 text-[10px] text-white backdrop-blur">
          <Icon className="h-2.5 w-2.5" aria-hidden />
          {item.source_platform === 'twitter' ? 'X' : item.source_platform.slice(0, 2).toUpperCase()}
        </span>
        {item.duration_seconds ? (
          <span className="absolute bottom-2 right-2 rounded bg-black/70 px-1.5 py-0.5 text-[10px] text-white">
            {Math.floor(item.duration_seconds / 60)}:
            {String(item.duration_seconds % 60).padStart(2, '0')}
          </span>
        ) : null}
      </Link>

      <div className="space-y-2 p-3">
        <h3 className="line-clamp-2 text-[12.5px] font-medium leading-snug">{item.title}</h3>
        {item.creator_name ? (
          <p className="truncate text-[11px] text-muted">{item.creator_name}</p>
        ) : null}

        <div className="flex flex-wrap items-center gap-1.5">
          <Badge tone={stageTone[item.stage]}>{capitalise(item.stage)}</Badge>
          <Badge tone={priorityTone[item.priority]}>{capitalise(item.priority)}</Badge>
          {failed ? <Badge tone="urgent">Metadata failed</Badge> : null}
        </div>

        {item.why_saved ? (
          <p className="line-clamp-2 text-[11px] leading-relaxed text-muted">{item.why_saved}</p>
        ) : item.summary ? (
          <p className="line-clamp-2 text-[11px] leading-relaxed text-muted">{item.summary}</p>
        ) : null}
      </div>
    </article>
  )
}

export function ContentCardSkeleton() {
  return (
    <div className="overflow-hidden rounded-[var(--radius-card)] border border-line bg-panel">
      <div className={cn('aspect-[4/5] animate-pulse bg-foreground/5')} />
      <div className="space-y-2 p-3">
        <div className="h-3 w-4/5 animate-pulse rounded bg-foreground/5" />
        <div className="h-3 w-2/5 animate-pulse rounded bg-foreground/5" />
      </div>
    </div>
  )
}

function capitalise(value: string): string {
  return value.charAt(0).toUpperCase() + value.slice(1)
}
