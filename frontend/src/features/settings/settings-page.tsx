import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Check, Plus, Smartphone, Trash2 } from 'lucide-react'
import { apiFetch } from '@/lib/api'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { useLogout, useMe, useRevokeSession } from '@/features/auth/auth-api'
import { formatDate } from '@/lib/utils'

interface Account {
  id: string
  platform: string
  handle: string
  display_name: string | null
  is_active: boolean
}

export function SettingsPage() {
  const me = useMe()
  const logout = useLogout()
  const revoke = useRevokeSession()
  const queryClient = useQueryClient()
  const [adding, setAdding] = useState(false)
  const [platform, setPlatform] = useState('instagram')
  const [handle, setHandle] = useState('')

  const accounts = useQuery({
    queryKey: ['accounts'],
    queryFn: () => apiFetch<Account[]>('/accounts'),
  })

  const telegram = useQuery({
    queryKey: ['telegram-status'],
    queryFn: () => apiFetch<Record<string, unknown>>('/telegram/status'),
    retry: false,
  })

  const createAccount = useMutation({
    mutationFn: () =>
      apiFetch<Account>('/accounts', { method: 'POST', body: { platform, handle } }),
    onSuccess: () => {
      setHandle('')
      setAdding(false)
      queryClient.invalidateQueries({ queryKey: ['accounts'] })
    },
  })

  const deleteAccount = useMutation({
    mutationFn: (id: string) => apiFetch<void>(`/accounts/${id}`, { method: 'DELETE' }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['accounts'] }),
  })

  return (
    <div className="max-w-3xl space-y-4">
      <h1 className="text-xl font-semibold tracking-tight">Settings</h1>

      <section className="rounded-[var(--radius-card)] border border-line bg-panel">
        <header className="flex items-center border-b border-line px-4 py-3">
          <div>
            <h2 className="text-[12.5px] font-medium">Publishing accounts</h2>
            <p className="mt-0.5 text-[10.5px] text-muted">Destinations shown on every card.</p>
          </div>
          <Button size="sm" className="ml-auto" onClick={() => setAdding((v) => !v)}>
            <Plus className="h-3 w-3" aria-hidden />
            Add
          </Button>
        </header>

        {adding ? (
          <form
            onSubmit={(event) => {
              event.preventDefault()
              if (handle.trim()) createAccount.mutate()
            }}
            className="flex flex-wrap gap-2 border-b border-line p-3"
          >
            <select
              value={platform}
              onChange={(event) => setPlatform(event.target.value)}
              aria-label="Platform"
              className="h-8 rounded-md border border-line bg-panel-2 px-2 text-[12px]"
            >
              <option value="instagram">Instagram</option>
              <option value="youtube">YouTube</option>
              <option value="twitter">X</option>
            </select>
            <input
              autoFocus
              value={handle}
              onChange={(event) => setHandle(event.target.value)}
              placeholder="@handle"
              aria-label="Handle"
              className="h-8 flex-1 rounded-md border border-line bg-panel-2 px-2 text-[12px] outline-none"
            />
            <Button size="sm" type="submit" disabled={createAccount.isPending}>
              Save
            </Button>
          </form>
        ) : null}

        <div className="divide-y divide-line">
          {(accounts.data ?? []).length === 0 ? (
            <p className="p-4 text-[12px] text-muted">No accounts yet.</p>
          ) : (
            accounts.data?.map((account) => (
              <div key={account.id} className="flex items-center gap-2.5 px-4 py-2.5">
                <span className="text-[12px] capitalize">{account.platform}</span>
                <span className="text-[12px] text-muted">{account.handle}</span>
                <Badge tone={account.is_active ? 'ready' : 'neutral'} className="ml-auto">
                  {account.is_active ? 'active' : 'paused'}
                </Badge>
                <button
                  type="button"
                  aria-label={`Delete ${account.handle}`}
                  onClick={() => deleteAccount.mutate(account.id)}
                  className="text-muted hover:text-red-400"
                >
                  <Trash2 className="h-3.5 w-3.5" aria-hidden />
                </button>
              </div>
            ))
          )}
        </div>
      </section>

      <section className="rounded-[var(--radius-card)] border border-line bg-panel">
        <header className="border-b border-line px-4 py-3">
          <h2 className="text-[12.5px] font-medium">Security</h2>
        </header>
        <div className="space-y-3 p-4">
          <div className="flex items-center gap-2 text-[12px]">
            <span>PIN</span>
            <span className="text-muted">••••••</span>
            <span className="ml-auto text-[10.5px] text-muted">Change PIN: PATCH /auth/pin</span>
          </div>
          <div className="h-px bg-line" />
          <p className="text-[10.5px] uppercase tracking-wide text-muted">Active devices</p>
          {(me.data?.sessions ?? []).map((session) => (
            <div key={session.id} className="flex items-center gap-2 text-[11.5px]">
              <Smartphone className="h-3.5 w-3.5 text-muted" aria-hidden />
              <span>{session.device_label ?? 'Unknown'}</span>
              <span className="text-muted">{session.ip_address ?? ''}</span>
              <span className="text-muted">{formatDate(session.created_at)}</span>
              {session.is_current ? (
                <Badge tone="ready" className="ml-auto">
                  <Check className="h-2.5 w-2.5" aria-hidden /> this device
                </Badge>
              ) : (
                <button
                  type="button"
                  onClick={() => revoke.mutate(session.id)}
                  className="ml-auto text-[10.5px] text-red-400"
                >
                  Revoke
                </button>
              )}
            </div>
          ))}
        </div>
      </section>

      <section className="rounded-[var(--radius-card)] border border-line bg-panel">
        <header className="border-b border-line px-4 py-3">
          <h2 className="text-[12.5px] font-medium">Telegram</h2>
        </header>
        <div className="space-y-2 p-4 text-[11.5px]">
          {telegram.isLoading ? (
            <p className="text-muted">Checking…</p>
          ) : telegram.isError ? (
            <p className="text-muted">Status unavailable.</p>
          ) : (
            <>
              <div className="flex items-center gap-2">
                <span
                  className={`h-1.5 w-1.5 rounded-full ${
                    telegram.data?.configured ? 'bg-stage-ready' : 'bg-stage-editing'
                  }`}
                />
                <span>{telegram.data?.configured ? `@${telegram.data?.bot ?? ''}` : 'Not configured'}</span>
              </div>
              <p className="text-[10.5px] text-muted">
                Allowed chats: {String(telegram.data?.allowed_chats ?? 0)}
                {telegram.data?.reachable === false ? ' · API unreachable from this network' : ''}
              </p>
            </>
          )}
          <Button size="sm" variant="outline" onClick={() => logout.mutate()}>
            Sign out
          </Button>
        </div>
      </section>
    </div>
  )
}
