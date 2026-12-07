import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Instagram, Link2, Plus, Twitter, Youtube } from 'lucide-react'
import { apiFetch } from '@/lib/api'
import { Button } from '@/components/ui/button'
import { Tabs } from '@/components/ui/tabs'

type Platform = 'instagram' | 'youtube' | 'twitter' | 'tiktok' | 'other'

interface Profile {
  id: string
  platform: Platform
  handle: string
  profile_url: string
}

interface Creator {
  id: string
  name: string
  bio: string | null
  niche: string | null
  notes: string | null
  profiles: Profile[]
}

const ICONS: Record<Platform, React.ComponentType<{ className?: string }>> = {
  instagram: Instagram,
  youtube: Youtube,
  twitter: Twitter,
  tiktok: Instagram,
  other: Link2,
}

export function CreatorsPage() {
  const queryClient = useQueryClient()
  const [filter, setFilter] = useState<Platform | 'all'>('all')
  const [adding, setAdding] = useState(false)
  const [name, setName] = useState('')
  const [handle, setHandle] = useState('')
  const [platform, setPlatform] = useState<Platform>('instagram')
  const [niche, setNiche] = useState('')

  const creators = useQuery({
    queryKey: ['creators', 'all'],
    queryFn: () => apiFetch<Creator[]>('/creators'),
  })

  const all = creators.data ?? []
  const countFor = (platform: Platform) =>
    all.filter((creator) => creator.profiles.some((profile) => profile.platform === platform)).length
  const items =
    filter === 'all'
      ? all
      : all.filter((creator) => creator.profiles.some((profile) => profile.platform === filter))

  const create = useMutation({
    mutationFn: () =>
      apiFetch<Creator>('/creators', {
        method: 'POST',
        body: {
          name,
          niche: niche || undefined,
          profiles: handle
            ? [{ platform, handle, profile_url: `https://${platform}.com/${handle.replace('@', '')}` }]
            : [],
        },
      }),
    onSuccess: () => {
      setName('')
      setHandle('')
      setNiche('')
      setAdding(false)
      queryClient.invalidateQueries({ queryKey: ['creators'] })
    },
  })

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-end gap-3">
        <div>
          <h1 className="t-display">Creators</h1>
          <p className="mt-0.5 text-[13px] text-muted">{items.length} saved</p>
        </div>
        <Button size="sm" className="ml-auto" onClick={() => setAdding((v) => !v)}>
          <Plus className="h-3.5 w-3.5" aria-hidden />
          Add creator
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
            value={name}
            onChange={(event) => setName(event.target.value)}
            placeholder="Name"
            aria-label="Creator name"
            className="h-9 w-40 rounded-lg border border-line bg-panel-2 px-2.5 text-[12px] outline-none"
          />
          <select
            value={platform}
            onChange={(event) => setPlatform(event.target.value as Platform)}
            aria-label="Platform"
            className="h-9 rounded-lg border border-line bg-panel-2 px-2 text-[12px]"
          >
            <option value="instagram">Instagram</option>
            <option value="youtube">YouTube</option>
            <option value="twitter">X</option>
          </select>
          <input
            value={handle}
            onChange={(event) => setHandle(event.target.value)}
            placeholder="@handle"
            aria-label="Handle"
            className="h-9 w-36 rounded-lg border border-line bg-panel-2 px-2.5 text-[12px] outline-none"
          />
          <input
            value={niche}
            onChange={(event) => setNiche(event.target.value)}
            placeholder="Niche"
            aria-label="Niche"
            className="h-9 w-32 rounded-lg border border-line bg-panel-2 px-2.5 text-[12px] outline-none"
          />
          <Button size="sm" type="submit" disabled={!name || create.isPending}>
            Save
          </Button>
        </form>
      ) : null}

      <Tabs
        value={filter}
        onChange={(value) => setFilter(value as Platform | 'all')}
        items={[
          { value: 'all', label: 'All', count: all.length },
          { value: 'instagram', label: 'Instagram', count: countFor('instagram') },
          { value: 'youtube', label: 'YouTube', count: countFor('youtube') },
          { value: 'twitter', label: 'X', count: countFor('twitter') },
          { value: 'other', label: 'Website', count: countFor('other') },
        ]}
      />

      {items.length === 0 ? (
        <div className="rounded-[var(--radius-card)] border border-dashed border-line p-10 text-center text-[13px] text-muted">
          No creators yet.
        </div>
      ) : (
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
          {items.map((creator) => (
            <article key={creator.id} className="rounded-[var(--radius-card)] border border-line bg-panel p-3">
              <div className="flex items-center gap-2.5">
                <div className="grid h-10 w-10 place-items-center rounded-full border border-line bg-foreground/5 text-[12px] font-medium">
                  {creator.name.slice(0, 2).toUpperCase()}
                </div>
                <div className="min-w-0">
                  <h3 className="truncate t-card">{creator.name}</h3>
                  <p className="truncate text-[10.5px] text-muted">{creator.niche ?? 'no niche'}</p>
                </div>
              </div>
              {creator.bio ? (
                <p className="mt-2 line-clamp-2 text-[11px] text-muted">{creator.bio}</p>
              ) : null}
              <div className="mt-2.5 flex flex-wrap items-center gap-1.5">
                {creator.profiles.map((profile) => {
                  const Icon = ICONS[profile.platform] ?? Instagram
                  return (
                    <a
                      key={profile.id}
                      href={profile.profile_url}
                      target="_blank"
                      rel="noreferrer"
                      aria-label={`${creator.name} on ${profile.platform}`}
                      className="grid h-6 w-6 place-items-center rounded border border-line bg-foreground/5 text-muted hover:text-foreground"
                    >
                      <Icon className="h-3 w-3" aria-hidden />
                    </a>
                  )
                })}
              </div>
            </article>
          ))}
        </div>
      )}
    </div>
  )
}
