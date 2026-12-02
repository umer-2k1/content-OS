import { useMemo, useRef, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import DOMPurify from 'dompurify'
import { ImagePlus, Loader2, Paperclip, Pin, Plus, Save, Trash2 } from 'lucide-react'
import { apiFetch } from '@/lib/api'
import { Button } from '@/components/ui/button'
import { Tabs } from '@/components/ui/tabs'
import { RichTextEditor, type RichTextValue } from '@/components/ui/rich-text-editor'
import { cn, formatDate } from '@/lib/utils'

interface Attachment {
  id: string
  url: string
  file_name: string
  mime_type: string | null
  size_bytes: number | null
}

interface Note {
  id: string
  title: string
  body_md: string
  body_html: string | null
  category: string | null
  is_pinned: boolean
  updated_at: string
}

const CATEGORIES = [
  { value: 'all', label: 'All' },
  { value: 'technique', label: 'Techniques' },
  { value: 'hook', label: 'Hooks' },
  { value: 'learning', label: 'Learnings' },
  { value: 'idea', label: 'Ideas' },
  { value: 'process', label: 'Process' },
]

export function NotesPage() {
  const queryClient = useQueryClient()
  const [category, setCategory] = useState('all')
  const [selected, setSelected] = useState<string | null>(null)
  const [draft, setDraft] = useState<RichTextValue>({ html: '', text: '' })
  const [dirty, setDirty] = useState(false)

  const notes = useQuery({
    queryKey: ['notes', category],
    queryFn: () => apiFetch<Note[]>(`/notes${category === 'all' ? '' : `?category=${category}`}`),
  })

  const create = useMutation({
    mutationFn: () =>
      apiFetch<Note>('/notes', {
        method: 'POST',
        body: { title: 'Untitled note', body_md: '', body_html: '', category: category === 'all' ? 'technique' : category },
      }),
    onSuccess: (note) => {
      queryClient.invalidateQueries({ queryKey: ['notes'] })
      setSelected(note.id)
      setDraft({ html: '', text: '' })
      setDirty(false)
    },
  })

  const save = useMutation({
    mutationFn: ({ id, patch }: { id: string; patch: Record<string, unknown> }) =>
      apiFetch<Note>(`/notes/${id}`, { method: 'PATCH', body: patch }),
    onSuccess: () => {
      setDirty(false)
      queryClient.invalidateQueries({ queryKey: ['notes'] })
    },
  })

  const pin = useMutation({
    mutationFn: ({ id, value }: { id: string; value: boolean }) =>
      apiFetch<Note>(`/notes/${id}`, { method: 'PATCH', body: { is_pinned: value } }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['notes'] }),
  })

  const remove = useMutation({
    mutationFn: (id: string) => apiFetch<void>(`/notes/${id}`, { method: 'DELETE' }),
    onSuccess: () => {
      setSelected(null)
      queryClient.invalidateQueries({ queryKey: ['notes'] })
    },
  })

  const fileInput = useRef<HTMLInputElement | null>(null)
  const noteId = selected

  const attachments = useQuery({
    queryKey: ['notes', 'attachments', noteId],
    queryFn: () => apiFetch<Attachment[]>(`/notes/${noteId}/attachments`),
    enabled: Boolean(noteId),
  })

  const upload = useMutation({
    mutationFn: async (file: File) => {
      const body = new FormData()
      body.append('file', file)
      const response = await fetch(
        `${import.meta.env.VITE_API_BASE_URL ?? '/api/v1'}/notes/${noteId}/attachments`,
        { method: 'POST', body, credentials: 'include' },
      )
      if (!response.ok) throw new Error('Upload failed')
      return (await response.json()) as Attachment
    },
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['notes', 'attachments', noteId] }),
  })

  const removeAttachment = useMutation({
    mutationFn: (id: string) =>
      apiFetch<void>(`/notes/${noteId}/attachments/${id}`, { method: 'DELETE' }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['notes', 'attachments', noteId] }),
  })

  const items = notes.data ?? []
  const active = useMemo(
    () => items.find((note) => note.id === selected) ?? null,
    [items, selected],
  )

  const open = (note: Note) => {
    setSelected(note.id)
    setDraft({ html: note.body_html ?? '', text: note.body_md })
    setDirty(false)
  }

  return (
    <div className="grid min-w-0 gap-4 lg:grid-cols-[320px_minmax(0,1fr)]">
      <div className="flex min-w-0 flex-col overflow-hidden rounded-[var(--radius-card)] border border-line bg-panel">
        <header className="flex items-center gap-2 border-b border-line px-3 py-2.5">
          <span className="t-card">Notes</span>
          <span className="t-meta">{items.length}</span>
          <Button
            size="icon"
            className="ml-auto h-7 w-7"
            onClick={() => create.mutate()}
            disabled={create.isPending}
            aria-label="New note"
          >
            {create.isPending ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Plus className="h-3.5 w-3.5" />}
          </Button>
        </header>

        <Tabs
          items={CATEGORIES}
          value={category}
          onChange={(value) => {
            setCategory(value)
            setSelected(null)
          }}
          className="px-1"
        />

        <div className="min-h-0 flex-1 overflow-y-auto">
          {items.length === 0 ? (
            <p className="p-4 t-meta">No notes yet. Add the first technique you want to remember.</p>
          ) : (
            items.map((note) => (
              <button
                key={note.id}
                type="button"
                onClick={() => open(note)}
                className={cn(
                  'block w-full border-b border-line px-3 py-2.5 text-left last:border-b-0 transition-colors hover:bg-foreground/5',
                  active?.id === note.id && 'bg-foreground/5',
                )}
              >
                <div className="flex items-center gap-1.5">
                  {note.is_pinned ? <Pin className="h-3 w-3 shrink-0 text-accent-soft" aria-hidden /> : null}
                  <span className="truncate text-[12.5px] font-medium">{note.title}</span>
                </div>
                <p className="mt-0.5 line-clamp-2 text-[11px] text-muted">{note.body_md}</p>
                <p className="mt-1 text-[10px] text-muted/80">
                  {note.category ?? 'uncategorised'} · {formatDate(note.updated_at)}
                </p>
              </button>
            ))
          )}
        </div>
      </div>

      <div className="flex min-w-0 flex-col rounded-[var(--radius-card)] border border-line bg-panel lg:h-[calc(100dvh-9.5rem)]">
        {active ? (
          <div className="mx-auto w-full max-w-3xl space-y-3 overflow-y-auto p-4 sm:p-5">
            <div className="flex items-center gap-2">
              <input
                value={active.title}
                onChange={(event) =>
                  save.mutate({ id: active.id, patch: { title: event.target.value } })
                }
                aria-label="Note title"
                className="min-w-0 flex-1 bg-transparent text-[15px] font-semibold tracking-tight outline-none"
              />
              <button
                type="button"
                onClick={() => pin.mutate({ id: active.id, value: !active.is_pinned })}
                className="flex items-center gap-1 rounded-md border border-line px-2 py-1 text-[11px] text-muted hover:text-foreground"
              >
                <Pin className="h-3 w-3" aria-hidden />
                {active.is_pinned ? 'Unpin' : 'Pin'}
              </button>
              <button
                type="button"
                onClick={() => remove.mutate(active.id)}
                aria-label="Delete note"
                className="grid h-7 w-7 place-items-center rounded-md border border-line text-muted hover:text-red-400"
              >
                <Trash2 className="h-3.5 w-3.5" aria-hidden />
              </button>
            </div>

            <div className="flex flex-wrap items-center gap-1.5">
              {(attachments.data ?? []).map((file) => (
                <span
                  key={file.id}
                  className="group flex items-center gap-1.5 rounded-lg border border-line bg-panel-2 px-2 py-1"
                >
                  {file.mime_type?.startsWith('image/') ? (
                    <img src={file.url} alt="" className="h-5 w-5 rounded object-cover" />
                  ) : (
                    <Paperclip className="h-3 w-3 text-muted" aria-hidden />
                  )}
                  <a
                    href={file.url}
                    target="_blank"
                    rel="noreferrer"
                    className="max-w-40 truncate text-[10.5px] text-muted hover:text-foreground"
                  >
                    {file.file_name}
                  </a>
                  <button
                    type="button"
                    aria-label={`Remove ${file.file_name}`}
                    onClick={() => removeAttachment.mutate(file.id)}
                    className="text-muted/60 hover:text-red-400"
                  >
                    ×
                  </button>
                </span>
              ))}
              <button
                type="button"
                onClick={() => fileInput.current?.click()}
                className="flex items-center gap-1 rounded-lg border border-dashed border-line px-2 py-1 text-[10.5px] text-muted hover:text-foreground"
              >
                {upload.isPending ? (
                  <Loader2 className="h-3 w-3 animate-spin" aria-hidden />
                ) : (
                  <ImagePlus className="h-3 w-3" aria-hidden />
                )}
                attach
              </button>
              <input
                ref={fileInput}
                type="file"
                hidden
                accept="image/*,application/pdf"
                onChange={(event) => {
                  const file = event.target.files?.[0]
                  if (file) upload.mutate(file)
                  event.target.value = ''
                }}
              />
            </div>

            <RichTextEditor
              key={active.id}
              initialHtml={draft.html}
              onChange={(value) => {
                setDraft(value)
                setDirty(true)
              }}
            />

            <div className="flex items-center gap-2">
              <Button
                size="sm"
                onClick={() =>
                  save.mutate({
                    id: active.id,
                    patch: { body_html: draft.html, body_md: draft.text.slice(0, 500) },
                  })
                }
                disabled={!dirty || save.isPending}
              >
                <Save className="h-3 w-3" aria-hidden />
                {save.isPending ? 'Saving…' : dirty ? 'Save note' : 'Saved'}
              </Button>
              <span className="t-meta">
                {dirty ? 'Unsaved changes' : `Updated ${formatDate(active.updated_at)}`}
              </span>
            </div>

            {active.body_html && !dirty ? (
              <div className="rounded-lg border border-line bg-panel-2/40 p-3">
                <p className="t-label mb-1.5">Preview</p>
                <div
                  className="note-preview text-[13px] leading-relaxed"
                  // content comes from the owner's own editor and is sanitised above
                  dangerouslySetInnerHTML={{ __html: DOMPurify.sanitize(active.body_html) }}
                />
              </div>
            ) : null}
          </div>
        ) : (
          <div className="grid min-h-[420px] place-items-center p-8 text-center">
            <div className="max-w-xs space-y-2">
              <div className="mx-auto grid h-10 w-10 place-items-center rounded-xl border border-line bg-panel-2">
                <Pin className="h-4 w-4 text-muted" aria-hidden />
              </div>
              <p className="t-card">No note selected</p>
              <p className="t-meta">
                Pick a note from the list, or press the plus to start one. Techniques, hooks and
                learnings all live here.
              </p>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
