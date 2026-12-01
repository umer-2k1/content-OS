import { useMemo, useState } from 'react'
import { Link2, Loader2, Plus, Search } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { cn } from '@/lib/utils'
import { useAddContent, useLibrary, useStageCounts, type Stage } from './library-api'
import { ContentCard, ContentCardSkeleton } from './content-card'

const STAGES: Array<{ value: Stage | 'all'; label: string }> = [
  { value: 'all', label: 'All' },
  { value: 'idea', label: 'Idea' },
  { value: 'recorded', label: 'Recorded' },
  { value: 'editing', label: 'Editing' },
  { value: 'ready', label: 'Ready' },
  { value: 'published', label: 'Published' },
]

export function LibraryPage() {
  const [stage, setStage] = useState<Stage | 'all'>('all')
  const [search, setSearch] = useState('')
  const [adding, setAdding] = useState(false)
  const [url, setUrl] = useState('')

  const filters = useMemo(
    () => ({ stage: stage === 'all' ? undefined : stage, q: search }),
    [stage, search],
  )
  const library = useLibrary(filters)
  const counts = useStageCounts()
  const add = useAddContent()

  const items = library.data?.items ?? []

  const submit = (event: React.FormEvent) => {
    event.preventDefault()
    if (!url.trim()) return
    add.mutate(
      { url: url.trim() },
      {
        onSuccess: () => {
          setUrl('')
          setAdding(false)
        },
      },
    )
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-end gap-3">
        <div>
          <h1 className="text-xl font-semibold tracking-tight">Library</h1>
          <p className="mt-0.5 text-[13px] text-muted">
            {counts.data ? `${counts.data.total} items` : 'loading…'}
          </p>
        </div>
        <div className="ml-auto flex gap-2">
          <div className="flex h-9 w-44 items-center gap-2 rounded-lg border border-line bg-panel-2 px-2.5 text-[12px] sm:w-64">
            <Search className="h-3.5 w-3.5 text-muted" aria-hidden />
            <input
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              placeholder="Search title, caption, notes…"
              className="w-full bg-transparent text-[12px] outline-none placeholder:text-muted"
              aria-label="Search library"
            />
          </div>
          <Button size="sm" onClick={() => setAdding((value) => !value)}>
            <Plus className="h-3.5 w-3.5" aria-hidden />
            Add URL
          </Button>
        </div>
      </div>

      {adding ? (
        <form onSubmit={submit} className="flex flex-wrap gap-2 rounded-[var(--radius-card)] border border-line bg-panel p-3">
          <div className="flex min-w-0 flex-1 items-center gap-2 rounded-lg border border-line bg-panel-2 px-2.5">
            <Link2 className="h-3.5 w-3.5 text-muted" aria-hidden />
            <input
              autoFocus
              value={url}
              onChange={(event) => setUrl(event.target.value)}
              placeholder="Paste an Instagram, YouTube, X or TikTok link"
              className="h-9 w-full bg-transparent text-[12px] outline-none placeholder:text-muted"
              aria-label="Content URL"
            />
          </div>
          <Button type="submit" size="sm" disabled={add.isPending}>
            {add.isPending ? <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden /> : null}
            Save
          </Button>
        </form>
      ) : null}

      {add.isError ? (
        <p className="text-[12px] text-red-400">
          {(add.error as Error).message} — open the original link if it already exists.
        </p>
      ) : null}

      <div className="flex flex-wrap items-center gap-2">
        {STAGES.map((option) => {
          const active = stage === option.value
          const count =
            option.value === 'all'
              ? counts.data?.total
              : counts.data?.counts?.[option.value]
          return (
            <button
              key={option.value}
              type="button"
              onClick={() => setStage(option.value)}
              className={cn(
                'rounded-full px-2.5 py-1 text-[11px] transition-colors',
                active
                  ? 'bg-foreground/10 text-foreground'
                  : 'border border-line text-muted hover:text-foreground',
              )}
            >
              {option.label}
              {typeof count === 'number' ? ` ${count}` : ''}
            </button>
          )
        })}
      </div>

      {library.isLoading ? (
        <div className="grid grid-cols-2 gap-4 md:grid-cols-3 xl:grid-cols-4">
          {Array.from({ length: 8 }).map((_, index) => (
            <ContentCardSkeleton key={index} />
          ))}
        </div>
      ) : items.length === 0 ? (
        <div className="rounded-[var(--radius-card)] border border-dashed border-line p-10 text-center">
          <p className="text-[13px]">Nothing here yet.</p>
          <p className="mt-1 text-[12px] text-muted">
            Send a reel to your Telegram bot, or paste a link above.
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-2 gap-4 md:grid-cols-3 xl:grid-cols-4">
          {items.map((item) => (
            <ContentCard key={item.id} item={item} />
          ))}
        </div>
      )}
    </div>
  )
}
