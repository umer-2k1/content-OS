import { useEffect, useMemo, useRef, useState } from 'react'
import { useNavigate } from '@tanstack/react-router'
import { useQuery } from '@tanstack/react-query'
import { CornerDownLeft, Search } from 'lucide-react'
import { apiFetch } from '@/lib/api'
import { cn } from '@/lib/utils'

interface Hit {
  id: string
  title: string
  score?: number
  platform?: string
  stage?: string
  niche?: string
  artist?: string
  category?: string
}

interface SearchResponse {
  content?: Hit[]
  music?: Hit[]
  creators?: Hit[]
  notes?: Hit[]
  semantic?: boolean
}

const GROUPS = [
  { key: 'content', label: 'Library', to: '/library/$itemId' },
  { key: 'notes', label: 'Notes', to: '/notes' },
  { key: 'creators', label: 'Creators', to: '/creators' },
  { key: 'music', label: 'Music', to: '/music' },
] as const

/**
 * Command palette. The search input in the header opens this, so a query is one
 * keystroke away from becoming a real page instead of a dead box.
 */
export function SearchCommand({ open, onOpenChange }: { open: boolean; onOpenChange: (open: boolean) => void }) {
  const [term, setTerm] = useState('')
  const [cursor, setCursor] = useState(0)
  const inputRef = useRef<HTMLInputElement | null>(null)
  const navigate = useNavigate()

  const debounced = useDebounced(term, 180)

  const results = useQuery({
    queryKey: ['search', debounced],
    queryFn: () => apiFetch<SearchResponse>(`/search?q=${encodeURIComponent(debounced)}&limit=6`),
    enabled: open && debounced.trim().length > 1,
    staleTime: 20_000,
  })

  const flat = useMemo(() => {
    const rows: Array<{ group: string; to: string; hit: Hit }> = []
    if (!results.data) return rows
    for (const group of GROUPS) {
      const hits = results.data[group.key] ?? []
      for (const hit of hits) rows.push({ group: group.label, to: group.to, hit })
    }
    return rows
  }, [results.data])

  useEffect(() => {
    if (open) {
      setTerm('')
      setCursor(0)
      requestAnimationFrame(() => inputRef.current?.focus())
    }
  }, [open])

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'k') {
        event.preventDefault()
        onOpenChange(!open)
      }
      if (!open) return
      if (event.key === 'Escape') onOpenChange(false)
      if (event.key === 'ArrowDown') {
        event.preventDefault()
        setCursor((value) => Math.min(value + 1, flat.length - 1))
      }
      if (event.key === 'ArrowUp') {
        event.preventDefault()
        setCursor((value) => Math.max(value - 1, 0))
      }
      if (event.key === 'Enter' && flat[cursor]) {
        event.preventDefault()
        openHit(flat[cursor])
      }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  })

  const openHit = (row: { to: string; hit: Hit }) => {
    onOpenChange(false)
    if (row.to === '/library/$itemId') {
      navigate({ to: '/library/$itemId', params: { itemId: row.hit.id } })
    } else {
      navigate({ to: row.to })
    }
  }

  if (!open) return null

  return (
    <div
      className="fixed inset-0 z-50 flex items-start justify-center bg-black/50 pt-[12vh] backdrop-blur-sm"
      role="dialog"
      aria-modal="true"
      aria-label="Search"
      onClick={() => onOpenChange(false)}
    >
      <div
        className="w-full max-w-xl overflow-hidden rounded-xl border border-line bg-panel shadow-2xl"
        onClick={(event) => event.stopPropagation()}
      >
        <div className="flex items-center gap-2 border-b border-line px-3">
          <Search className="h-4 w-4 text-muted" aria-hidden />
          <input
            ref={inputRef}
            value={term}
            onChange={(event) => {
              setTerm(event.target.value)
              setCursor(0)
            }}
            placeholder="Search content, notes, creators, music…"
            aria-label="Search everything"
            className="h-11 w-full bg-transparent text-[13px] outline-none placeholder:text-muted"
          />
          <kbd className="rounded border border-line px-1 text-[10px] text-muted">esc</kbd>
        </div>

        <div className="max-h-[52vh] overflow-y-auto p-1.5">
          {debounced.trim().length <= 1 ? (
            <p className="px-3 py-6 text-center t-meta">Type at least two characters.</p>
          ) : results.isLoading ? (
            <p className="px-3 py-6 text-center t-meta">Searching…</p>
          ) : flat.length === 0 ? (
            <p className="px-3 py-6 text-center t-meta">No matches for “{debounced}”.</p>
          ) : (
            flat.map((row, index) => (
              <button
                key={`${row.group}-${row.hit.id}`}
                type="button"
                onClick={() => openHit(row)}
                onMouseEnter={() => setCursor(index)}
                className={cn(
                  'flex w-full items-center gap-2 rounded-lg px-2.5 py-2 text-left',
                  index === cursor ? 'bg-foreground/8' : 'hover:bg-foreground/5',
                )}
              >
                <span className="w-16 shrink-0 text-[10px] uppercase tracking-wide text-muted">
                  {row.group}
                </span>
                <span className="min-w-0 flex-1 truncate text-[12.5px]">{row.hit.title}</span>
                {row.hit.stage ? (
                  <span className="text-[10px] capitalize text-muted">{row.hit.stage}</span>
                ) : row.hit.artist ? (
                  <span className="truncate text-[10px] text-muted">{row.hit.artist}</span>
                ) : null}
                {index === cursor ? (
                  <CornerDownLeft className="h-3 w-3 text-muted" aria-hidden />
                ) : null}
              </button>
            ))
          )}
        </div>

        <div className="flex items-center gap-3 border-t border-line px-3 py-1.5 text-[10px] text-muted">
          <span>↑↓ to move</span>
          <span>↵ to open</span>
          {results.data?.semantic ? <span className="ml-auto">semantic</span> : null}
        </div>
      </div>
    </div>
  )
}

function useDebounced<T>(value: T, delay: number): T {
  const [debounced, setDebounced] = useState(value)
  useEffect(() => {
    const timer = setTimeout(() => setDebounced(value), delay)
    return () => clearTimeout(timer)
  }, [value, delay])
  return debounced
}
