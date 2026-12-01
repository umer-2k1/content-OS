import { useEffect } from 'react'
import { useNavigate } from '@tanstack/react-router'
import { Loader2 } from 'lucide-react'
import { isUnauthorized, useMe } from '@/features/auth/auth-api'

/**
 * Client-side guard. A 401 sends the owner to /login; a network failure shows a
 * retry panel instead, so a cold backend never looks like a signed-out session.
 */
export function AuthGate({ children }: { children: React.ReactNode }) {
  const me = useMe()
  const navigate = useNavigate()

  useEffect(() => {
    if (me.isError && isUnauthorized(me.error)) {
      navigate({ to: '/login', replace: true })
    }
  }, [me.isError, me.error, navigate])

  if (me.isLoading) {
    return (
      <div className="grid min-h-dvh place-items-center">
        <Loader2 className="h-5 w-5 animate-spin text-muted" aria-label="Loading" />
      </div>
    )
  }

  if (me.isError && !isUnauthorized(me.error)) {
    return (
      <div className="grid min-h-dvh place-items-center px-4">
        <div className="rounded-[var(--radius-card)] border border-line bg-panel p-6 text-center">
          <p className="text-sm">Cannot reach the API.</p>
          <p className="mt-1 text-[12px] text-muted">Start the backend, then try again.</p>
          <button
            type="button"
            onClick={() => me.refetch()}
            className="mt-4 rounded-lg bg-accent px-3 py-2 text-sm text-white"
          >
            Retry
          </button>
        </div>
      </div>
    )
  }

  if (me.isError) return null

  return <>{children}</>
}
