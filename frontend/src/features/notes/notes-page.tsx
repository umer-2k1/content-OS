import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Pin, Plus } from 'lucide-react'
import { apiFetch } from '@/lib/api'
import { Button } from '@/components/ui/button'
import { cn } from '@/lib/utils'
import { formatDate } from '@/lib/utils'

interface Note {
  id: string
  title: string
  body_md: string
  category: string | null
  is_pinned: boolean
  updated_at: string
}

export function NotesPage() {
  const queryClient = useQueryClient()
  const [selected, setSelected] = useState<string | null>(null)
  const [creating, setCreating] = useState(false)
  const [title, setTitle] = useState('')
  const [body, setBody] = useState('')
  const [category, setCategory] = useState('technique')

  const notes = useQuery({
    queryKey: ['notes'],
    queryFn: () => apiFetch<Note[]>('/notes'),
  })

  const create = useMutation({
    mutationFn: () =>
      apiFetch<Note>('/notes', {
        method: 'POST',
        body: { title, body_md: body, category: category || undefined },
      }),
    onSuccess: (note) => {
      setTitle('')
      setBody('')
      setCreating(false)
      setSelected(note.id)
      queryClient.invalidateQueries({ queryKey: ['notes'] })
    },
  })

  const update = useMutation({
    mutationFn: ({ id, patch }: { id: string; patch: Record<string, unknown> }) =>
      apiFetch<Note>(`/notes/${id}`, { method: 'PATCH', body: patch }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['notes'] }),
  })

  const items = notes.data ?? []
  const active = items.find((note) => note.id === selected) ?? items[0] ?? null

  return (
    <div className="grid gap-4 lg:grid-cols-[280px_1fr]">
      <div className="rounded-[var(--radius-card)] border border-line bg-panel">
        <header className="flex items-center border-b border-line px-3 py-2.5">
          <span className="text-[13px] font-medium">Notes</span>
          <Button size="icon" className="ml-auto h-7 w-7" onClick={() => setCreating((v) => !v)} aria-label="New note">
            <Plus className="h-3.5 w-3.5" aria-hidden />
          </Button>
        </header>

        {creating ? (
          <form
            onSubmit={(event) => {
              event.preventDefault()
              if (title.trim()) create.mutate()
            }}
            className="space-y-2 border-b border-line p-2.5"
          >
            <input
              autoFocus
              value={title}
              onChange={(event) => setTitle(event.target.value)}
              placeholder="Note title"
              aria-label="Note title"
              className="h-8 w-full rounded-md border border-line bg-panel-2 px-2 text-[12px] outline-none"
            />
            <textarea
              value={body}
              onChange={(event) => setBody(event.target.value)}
              placeholder="What did you learn?"
              aria-label="Note body"
              rows={3}
              className="w-full rounded-md border border-line bg-panel-2 px-2 py-1 text-[11.5px] outline-none"
            />
            <div className="flex gap-2">
              <select
                value={category}
                onChange={(event) => setCategory(event.target.value)}
                aria-label="Category"
                className="h-7 flex-1 rounded-md border border-line bg-panel-2 px-1.5 text-[11px]"
              >
                <option value="technique">Technique</option>
                <option value="hook">Hook</option>
                <option value="learning">Learning</option>
                <option value="idea">Idea</option>
                <option value="process">Process</option>
              </select>
              <Button size="sm" type="submit" variant="subtle">
                Save
              </Button>
            </div>
          </form>
        ) : null}

        <div className="max-h-[60vh] overflow-y-auto">
          {items.length === 0 ? (
            <p className="p-4 text-[12px] text-muted">No notes yet.</p>
          ) : (
            items.map((note) => (
              <button
                key={note.id}
                type="button"
                onClick={() => setSelected(note.id)}
                className={cn(
                  'block w-full border-b border-line px-3 py-2.5 text-left last:border-b-0 hover:bg-foreground/5',
                  active?.id === note.id && 'bg-foreground/5',
                )}
              >
                <div className="flex items-center gap-1.5">
                  {note.is_pinned ? <Pin className="h-3 w-3 shrink-0 text-accent-soft" aria-hidden /> : null}
                  <span className="truncate text-[12px] font-medium">{note.title}</span>
                </div>
                <p className="mt-0.5 line-clamp-2 text-[10.5px] text-muted">{note.body_md}</p>
                <p className="mt-1 text-[9.5px] text-muted/80">
                  {note.category ?? 'uncategorised'} · {formatDate(note.updated_at)}
                </p>
              </button>
            ))
          )}
        </div>
      </div>

      <div className="rounded-[var(--radius-card)] border border-line bg-panel">
        {active ? (
          <div className="space-y-3 p-4">
            <div className="flex items-center gap-2">
              <h2 className="text-[14px] font-semibold">{active.title}</h2>
              <button
                type="button"
                onClick={() => update.mutate({ id: active.id, patch: { is_pinned: !active.is_pinned } })}
                className="ml-auto text-[11px] text-muted hover:text-foreground"
              >
                {active.is_pinned ? 'Unpin' : 'Pin'}
              </button>
            </div>
            <p className="whitespace-pre-wrap text-[12.5px] leading-relaxed">{active.body_md}</p>
          </div>
        ) : (
          <div className="grid min-h-48 place-items-center p-6 text-[13px] text-muted">
            Select a note, or write a new one.
          </div>
        )}
      </div>
    </div>
  )
}
