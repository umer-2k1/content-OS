import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Plus, Quote, Star, Trash2 } from 'lucide-react'
import { apiFetch } from '@/lib/api'
import { Button } from '@/components/ui/button'
import { Tabs } from '@/components/ui/tabs'
import { cn } from '@/lib/utils'

interface Hook {
  id: string
  text: string
  style: string | null
  source_label: string | null
  notes: string | null
  is_favorite: boolean
  created_at: string
}

const STYLES = [
  { value: 'all', label: 'All' },
  { value: 'curiosity', label: 'Curiosity' },
  { value: 'bold_claim', label: 'Bold claim' },
  { value: 'question', label: 'Question' },
  { value: 'story', label: 'Story' },
  { value: 'contrarian', label: 'Contrarian' },
  { value: 'number', label: 'Number' },
  { value: 'warning', label: 'Warning' },
]

/** Hook library: opening lines, kept separate because one reel gives you several. */
export function HooksPage() {
  const queryClient = useQueryClient()
  const [style, setStyle] = useState('all')
  const [adding, setAdding] = useState(false)
  const [text, setText] = useState('')
  const [newStyle, setNewStyle] = useState('curiosity')
  const [source, setSource] = useState('')

  const hooks = useQuery({
    queryKey: ['hooks', style],
    queryFn: () => apiFetch<Hook[]>(`/hooks${style === 'all' ? '' : `?style=${style}`}`),
  })

  const create = useMutation({
    mutationFn: () =>
      apiFetch<Hook>('/hooks', {
        method: 'POST',
        body: { text, style: newStyle, source_label: source || undefined },
      }),
    onSuccess: () => {
      setText('')
      setSource('')
      setAdding(false)
      queryClient.invalidateQueries({ queryKey: ['hooks'] })
    },
  })

  const toggleFav = useMutation({
    mutationFn: ({ id, value }: { id: string; value: boolean }) =>
      apiFetch<Hook>(`/hooks/${id}`, { method: 'PATCH', body: { is_favorite: value } }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['hooks'] }),
  })

  const remove = useMutation({
    mutationFn: (id: string) => apiFetch<void>(`/hooks/${id}`, { method: 'DELETE' }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['hooks'] }),
  })

  const items = hooks.data ?? []

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-end gap-3">
        <div>
          <h1 className="t-display">Hooks</h1>
          <p className="t-meta mt-0.5">{items.length} opening lines, saved for reuse</p>
        </div>
        <Button size="sm" className="ml-auto" onClick={() => setAdding((v) => !v)}>
          <Plus className="h-3.5 w-3.5" aria-hidden />
          Add hook
        </Button>
      </div>

      {adding ? (
        <form
          onSubmit={(event) => {
            event.preventDefault()
            if (text.trim().length > 1) create.mutate()
          }}
          className="space-y-2 rounded-[var(--radius-card)] border border-line bg-panel p-3"
        >
          <textarea
            autoFocus
            value={text}
            onChange={(event) => setText(event.target.value)}
            placeholder="The first line of the video, word for word."
            aria-label="Hook text"
            rows={2}
            className="w-full rounded-lg border border-line bg-panel-2 px-2.5 py-2 text-[13px] outline-none placeholder:text-muted"
          />
          <div className="flex flex-wrap gap-2">
            <select
              value={newStyle}
              onChange={(event) => setNewStyle(event.target.value)}
              aria-label="Hook style"
              className="h-8 rounded-md border border-line bg-panel-2 px-2 text-[12px]"
            >
              {STYLES.filter((s) => s.value !== 'all').map((s) => (
                <option key={s.value} value={s.value}>
                  {s.label}
                </option>
              ))}
            </select>
            <input
              value={source}
              onChange={(event) => setSource(event.target.value)}
              placeholder="Source (creator, link)"
              aria-label="Source"
              className="h-8 min-w-0 flex-1 rounded-md border border-line bg-panel-2 px-2 text-[12px] outline-none"
            />
            <Button size="sm" type="submit" disabled={create.isPending}>
              Save
            </Button>
          </div>
        </form>
      ) : null}

      <Tabs items={STYLES} value={style} onChange={setStyle} />

      {items.length === 0 ? (
        <div className="rounded-[var(--radius-card)] border border-dashed border-line p-10 text-center">
          <p className="text-[13px]">No hooks yet.</p>
          <p className="t-meta mt-1">Add the first line of a video that made you stop scrolling.</p>
        </div>
      ) : (
        <div className="grid gap-3 sm:grid-cols-2">
          {items.map((hook) => (
            <article
              key={hook.id}
              className="group rounded-[var(--radius-card)] border border-line bg-panel p-4"
            >
              <div className="flex items-start gap-2">
                <Quote className="mt-0.5 h-3.5 w-3.5 shrink-0 text-accent-soft" aria-hidden />
                <p className="text-[13.5px] leading-snug">{hook.text}</p>
              </div>

              <div className="mt-3 flex items-center gap-2">
                {hook.style ? (
                  <span className="rounded-full border border-line px-2 py-0.5 text-[10px] text-muted">
                    {hook.style.replace('_', ' ')}
                  </span>
                ) : null}
                {hook.source_label ? (
                  <span className="truncate text-[10.5px] text-muted">{hook.source_label}</span>
                ) : null}

                <button
                  type="button"
                  aria-label="Toggle favourite"
                  onClick={() => toggleFav.mutate({ id: hook.id, value: !hook.is_favorite })}
                  className="ml-auto"
                >
                  <Star
                    className={cn(
                      'h-3.5 w-3.5',
                      hook.is_favorite ? 'fill-stage-editing text-stage-editing' : 'text-muted',
                    )}
                    aria-hidden
                  />
                </button>
                <button
                  type="button"
                  aria-label="Delete hook"
                  onClick={() => remove.mutate(hook.id)}
                  className="text-muted/60 hover:text-red-400"
                >
                  <Trash2 className="h-3.5 w-3.5" aria-hidden />
                </button>
              </div>
            </article>
          ))}
        </div>
      )}
    </div>
  )
}
