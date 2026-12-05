import { useMemo, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Loader2, Music, Plus, Star } from 'lucide-react'
import { apiFetch } from '@/lib/api'
import { Button } from '@/components/ui/button'
import { cn } from '@/lib/utils'

interface Track {
  id: string
  title: string
  artist: string | null
  source_url: string | null
  genre: string | null
  mood: string | null
  usage_notes: string | null
  is_favorite: boolean
  personal_rating: number | null
}

interface Category {
  slug: string
  label: string
  description: string
  examples: string
  count: number
}

export function MusicPage() {
  const queryClient = useQueryClient()
  const [url, setUrl] = useState('')
  const [title, setTitle] = useState('')
  const [adding, setAdding] = useState(false)
  const [category, setCategory] = useState<string | null>(null)

  const categories = useQuery({
    queryKey: ['music', 'categories'],
    queryFn: () => apiFetch<Category[]>('/music/categories'),
  })

  const tracks = useQuery({
    queryKey: ['music', category],
    queryFn: () => apiFetch<Track[]>(`/music${category ? `?category=${category}` : ''}`),
  })

  const create = useMutation({
    mutationFn: () =>
      apiFetch<Track>('/music', { method: 'POST', body: { url: url || undefined, title: title || undefined } }),
    onSuccess: () => {
      setUrl('')
      setTitle('')
      setAdding(false)
      queryClient.invalidateQueries({ queryKey: ['music'] })
    },
  })

  const toggleFavorite = useMutation({
    mutationFn: ({ id, value }: { id: string; value: boolean }) =>
      apiFetch<Track>(`/music/${id}`, { method: 'PATCH', body: { is_favorite: value } }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['music'] }),
  })

  const items = useMemo(() => tracks.data ?? [], [tracks.data])
  const activeCategory = categories.data?.find((entry) => entry.slug === category)

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-end gap-3">
        <div>
          <h1 className="t-display">Music</h1>
          <p className="mt-0.5 text-[13px] text-muted">{items.length} tracks you can reuse</p>
        </div>
        <Button size="sm" className="ml-auto" onClick={() => setAdding((v) => !v)}>
          <Plus className="h-3.5 w-3.5" aria-hidden />
          Add track
        </Button>
      </div>

      {adding ? (
        <form
          onSubmit={(event) => {
            event.preventDefault()
            create.mutate()
          }}
          className="flex flex-wrap gap-2 rounded-[var(--radius-card)] border border-line bg-panel p-3"
        >
          <input
            autoFocus
            value={url}
            onChange={(event) => setUrl(event.target.value)}
            placeholder="Track link (Spotify, YouTube…)"
            aria-label="Track link"
            className="h-9 min-w-0 flex-1 rounded-lg border border-line bg-panel-2 px-2.5 text-[12px] outline-none placeholder:text-muted"
          />
          <input
            value={title}
            onChange={(event) => setTitle(event.target.value)}
            placeholder="Or just a name"
            aria-label="Track name"
            className="h-9 w-40 rounded-lg border border-line bg-panel-2 px-2.5 text-[12px] outline-none placeholder:text-muted"
          />
          <Button size="sm" type="submit" disabled={create.isPending || (!url && !title)}>
            {create.isPending ? <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden /> : null}
            Save
          </Button>
        </form>
      ) : null}

      <div className="flex flex-wrap items-center gap-1.5">
        <button
          type="button"
          onClick={() => setCategory(null)}
          className={cn(
            'rounded-full px-2.5 py-1 text-[11px] transition-colors',
            category === null ? 'bg-foreground/10 text-foreground' : 'border border-line text-muted hover:text-foreground',
          )}
        >
          All
        </button>
        {(categories.data ?? []).map((entry) => (
          <button
            key={entry.slug}
            type="button"
            onClick={() => setCategory(entry.slug === category ? null : entry.slug)}
            title={entry.description}
            className={cn(
              'rounded-full px-2.5 py-1 text-[11px] transition-colors',
              category === entry.slug
                ? 'bg-foreground/10 text-foreground'
                : 'border border-line text-muted hover:text-foreground',
              entry.count === 0 && 'opacity-45',
            )}
          >
            {entry.label}
            <span className="t-num ml-1 text-[10px] text-muted">{entry.count}</span>
          </button>
        ))}
      </div>

      {activeCategory ? (
        <p className="t-meta">
          {activeCategory.description} · e.g. {activeCategory.examples}
        </p>
      ) : null}

      {items.length === 0 ? (
        <div className="rounded-[var(--radius-card)] border border-dashed border-line p-10 text-center text-[13px] text-muted">
          No tracks yet. Add the ones you actually reuse, with a note on how to use them.
        </div>
      ) : (
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {items.map((track) => (
            <article key={track.id} className="flex gap-3 rounded-[var(--radius-card)] border border-line bg-panel p-3">
              <div className="grid h-14 w-14 shrink-0 place-items-center rounded-lg border border-line bg-foreground/5">
                <Music className="h-5 w-5 text-muted" aria-hidden />
              </div>
              <div className="min-w-0 flex-1">
                <div className="flex items-center gap-1.5">
                  <h3 className="truncate t-card">{track.title}</h3>
                  <button
                    type="button"
                    aria-label="Toggle favourite"
                    onClick={() => toggleFavorite.mutate({ id: track.id, value: !track.is_favorite })}
                    className="ml-auto shrink-0"
                  >
                    <Star
                      className={cn('h-3.5 w-3.5', track.is_favorite ? 'fill-stage-editing text-stage-editing' : 'text-muted')}
                      aria-hidden
                    />
                  </button>
                </div>
                <p className="text-[11px] capitalize text-muted">
                  {track.artist ?? 'Unknown artist'}
                  {track.genre ? ` · ${track.genre}` : ''}
                  {track.mood ? ` · ${track.mood}` : ''}
                </p>
                {track.usage_notes ? (
                  <p className="mt-1 line-clamp-2 text-[10.5px] leading-relaxed text-muted">{track.usage_notes}</p>
                ) : null}
              </div>
            </article>
          ))}
        </div>
      )}
    </div>
  )
}
