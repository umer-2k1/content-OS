import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Loader2, RefreshCw, Search, Sparkles } from 'lucide-react'
import { apiFetch } from '@/lib/api'
import { Badge } from '@/components/ui/badge'
import { cn } from '@/lib/utils'
import { Button } from '@/components/ui/button'

interface Model {
  id: string
  name: string
  provider: string
  context_length: number | null
  is_free: boolean
  prompt_price_per_m: number
  completion_price_per_m: number
  supports_tools: boolean
  supports_vision: boolean
}

interface StatusResponse {
  providers: Array<{ name: string; configured: boolean }>
  default_chat_model: string
  default_capture_model: string
  catalogue_cached: boolean
}

export function AiPage() {
  const [freeOnly, setFreeOnly] = useState(true)
  const [toolsOnly, setToolsOnly] = useState(true)
  const [query, setQuery] = useState('')

  const queryClient = useQueryClient()

  const saveModel = useMutation({
    mutationFn: ({ field, model }: { field: 'default_chat_model' | 'default_capture_model'; model: string }) =>
      apiFetch<unknown>('/ai/settings', { method: 'POST', body: { [field]: model } }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['ai', 'status'] }),
  })

  const [testResult, setTestResult] = useState<{ ok: boolean; provider?: string | null; model?: string | null; reply?: string | null; error?: string | null } | null>(null)

  const test = useMutation({
    mutationFn: () =>
      apiFetch<{ ok: boolean; provider?: string | null; model?: string | null; reply?: string | null; error?: string | null }>(
        '/ai/test',
        { method: 'POST' },
      ),
    onSuccess: (data) => setTestResult(data),
    onError: () => setTestResult({ ok: false, error: 'request failed' }),
  })

  const status = useQuery({
    queryKey: ['ai', 'status'],
    queryFn: () => apiFetch<StatusResponse>('/ai/status'),
  })

  const models = useQuery({
    queryKey: ['ai', 'models', freeOnly, toolsOnly],
    queryFn: () =>
      apiFetch<{ items: Model[]; total: number; note?: string }>(
        `/ai/models?free_only=${freeOnly}&tools_only=${toolsOnly}&limit=120`,
      ),
    staleTime: 60_000,
  })

  const items = (models.data?.items ?? []).filter((model) =>
    query ? model.id.toLowerCase().includes(query.toLowerCase()) : true,
  )

  return (
    <div className="space-y-5">
      <div>
        <h1 className="t-display">AI &amp; Models</h1>
        <p className="mt-0.5 text-[13px] text-muted">
          Live catalogue from the provider. Free models are rate limited, so the app falls
          back down this list automatically.
        </p>
      </div>

      <section className="grid gap-3 sm:grid-cols-3">
        {(status.data?.providers ?? []).map((provider) => (
          <div key={provider.name} className="rounded-[var(--radius-card)] border border-line bg-panel p-4">
            <div className="flex items-center gap-2">
              <span
                className={`h-2 w-2 rounded-full ${provider.configured ? 'bg-stage-ready' : 'bg-stage-editing'}`}
              />
              <span className="t-card capitalize">{provider.name}</span>
              <Badge tone={provider.configured ? 'ready' : 'neutral'} className="ml-auto">
                {provider.configured ? 'connected' : 'no key'}
              </Badge>
            </div>
          </div>
        ))}
      </section>

      <section className="flex flex-wrap items-center gap-3 rounded-[var(--radius-card)] border border-line bg-panel p-4">
        <div>
          <p className="text-[10px] uppercase tracking-wide text-muted">Connectivity</p>
          <p className="mt-1 text-[12px]">
            {testResult
              ? testResult.ok
                ? `${testResult.provider} · ${testResult.model} · "${testResult.reply}"`
                : `failed: ${testResult.error}`
              : 'not tested yet'}
          </p>
        </div>
        <Button size="sm" className="ml-auto" onClick={() => test.mutate()} disabled={test.isPending}>
          {test.isPending ? <Loader2 className="h-3 w-3 animate-spin" aria-hidden /> : null}
          Test the AI
        </Button>
      </section>

      <section className="grid gap-3 sm:grid-cols-2">
        <div className="rounded-[var(--radius-card)] border border-line bg-panel p-4">
          <p className="text-[10px] uppercase tracking-wide text-muted">Chat agent model</p>
          <p className="mt-1.5 truncate text-[12px]">{status.data?.default_chat_model || '—'}</p>
        </div>
        <div className="rounded-[var(--radius-card)] border border-line bg-panel p-4">
          <p className="text-[10px] uppercase tracking-wide text-muted">Capture extraction model</p>
          <p className="mt-1.5 truncate text-[12px]">{status.data?.default_capture_model || '—'}</p>
        </div>
      </section>

      <section className="rounded-[var(--radius-card)] border border-line">
        <header className="flex flex-wrap items-center gap-2 border-b border-line px-3 py-2.5">
          <Sparkles className="h-3.5 w-3.5 text-accent-soft" aria-hidden />
          <span className="t-card">Catalogue</span>
          <span className="text-[10.5px] text-muted">{models.data?.total ?? 0} models</span>

          <div className="ml-auto flex flex-wrap items-center gap-2">
            <div className="flex h-7 items-center gap-1.5 rounded-md border border-line bg-panel-2 px-2">
              <Search className="h-3 w-3 text-muted" aria-hidden />
              <input
                value={query}
                onChange={(event) => setQuery(event.target.value)}
                placeholder="Filter"
                aria-label="Filter models"
                className="w-28 bg-transparent text-[11px] outline-none"
              />
            </div>
            <Button
              size="sm"
              variant={freeOnly ? 'subtle' : 'outline'}
              onClick={() => setFreeOnly((value) => !value)}
            >
              Free only
            </Button>
            <Button
              size="sm"
              variant={toolsOnly ? 'subtle' : 'outline'}
              onClick={() => setToolsOnly((value) => !value)}
            >
              Tools
            </Button>
            <Button size="sm" variant="outline" onClick={() => models.refetch()} aria-label="Refresh catalogue">
              <RefreshCw className="h-3 w-3" aria-hidden />
            </Button>
          </div>
        </header>

        {models.isLoading ? (
          <p className="p-4 text-[12px] text-muted">Loading catalogue…</p>
        ) : models.data?.note ? (
          <p className="p-4 text-[12px] text-muted">{models.data.note}</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-[11.5px]">
              <thead className="bg-foreground/5 text-[10px] uppercase tracking-wide text-muted">
                <tr>
                  <th className="px-3 py-2 text-left">Model</th>
                  <th className="hidden px-3 py-2 text-left sm:table-cell">Context</th>
                  <th className="px-3 py-2 text-left">Price</th>
                  <th className="hidden px-3 py-2 text-left md:table-cell">Capabilities</th>
                  <th className="px-3 py-2 text-right">Use for</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {items.map((model) => (
                  <tr key={model.id} className="hover:bg-foreground/5">
                    <td className="max-w-[320px] truncate px-3 py-2">{model.id}</td>
                    <td className="hidden px-3 py-2 sm:table-cell">
                      {model.context_length ? `${Math.round(model.context_length / 1000)}k` : '—'}
                    </td>
                    <td className="px-3 py-2">
                      {model.is_free ? (
                        <span className="text-stage-ready">free</span>
                      ) : (
                        <span className="text-muted">
                          ${model.prompt_price_per_m} / ${model.completion_price_per_m}
                        </span>
                      )}
                    </td>
                    <td className="hidden px-3 py-2 text-muted md:table-cell">
                      {[model.supports_tools ? 'tools' : null, model.supports_vision ? 'vision' : null]
                        .filter(Boolean)
                        .join(' · ') || '—'}
                    </td>
                    <td className="whitespace-nowrap px-3 py-2 text-right">
                      <button
                        type="button"
                        disabled={saveModel.isPending}
                        onClick={() => saveModel.mutate({ field: 'default_chat_model', model: `openrouter/${model.id}` })}
                        className={cn(
                          'rounded border border-line px-1.5 py-0.5 text-[10px] text-muted hover:text-foreground',
                          status.data?.default_chat_model?.endsWith(model.id) && 'border-accent/40 text-accent-soft',
                        )}
                      >
                        chat
                      </button>
                      <button
                        type="button"
                        disabled={saveModel.isPending}
                        onClick={() =>
                          saveModel.mutate({ field: 'default_capture_model', model: `openrouter/${model.id}` })
                        }
                        className={cn(
                          'ml-1 rounded border border-line px-1.5 py-0.5 text-[10px] text-muted hover:text-foreground',
                          status.data?.default_capture_model?.endsWith(model.id) && 'border-accent/40 text-accent-soft',
                        )}
                      >
                        capture
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  )
}
