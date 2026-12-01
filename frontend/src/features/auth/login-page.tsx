import { useCallback, useEffect, useState } from 'react'
import { useNavigate } from '@tanstack/react-router'
import { Delete, Loader2, Lock } from 'lucide-react'
import { ApiError } from '@/lib/api'
import { cn } from '@/lib/utils'
import { useLogin, useMe } from './auth-api'

const PIN_LENGTH = 6

/**
 * PIN screen. Numeric keypad first because this is used on a phone in one hand;
 * physical keyboard input works too, so desktop is not a second-class case.
 */
export function LoginPage() {
  const navigate = useNavigate()
  const me = useMe()
  const login = useLogin()
  const [pin, setPin] = useState('')
  const [error, setError] = useState<string | null>(null)

  const submit = useCallback(
    (value: string) => {
      setError(null)
      login.mutate(value, {
        onSuccess: () => navigate({ to: '/' }),
        onError: (err) => {
          setPin('')
          if (err instanceof ApiError) {
            setError(
              err.code === 'pin_locked'
                ? 'Too many attempts. Locked for 15 minutes.'
                : 'Incorrect PIN.',
            )
          } else {
            setError('Cannot reach the server.')
          }
        },
      })
    },
    [login, navigate],
  )

  const press = useCallback(
    (digit: string) => {
      if (login.isPending) return
      setError(null)
      setPin((current) => {
        if (current.length >= PIN_LENGTH) return current
        const next = current + digit
        if (next.length === PIN_LENGTH) queueMicrotask(() => submit(next))
        return next
      })
    },
    [login.isPending, submit],
  )

  const backspace = useCallback(() => {
    setError(null)
    setPin((current) => current.slice(0, -1))
  }, [])

  useEffect(() => {
    if (me.isSuccess) navigate({ to: '/' })
  }, [me.isSuccess, navigate])

  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      if (/^\d$/.test(event.key)) press(event.key)
      if (event.key === 'Backspace') backspace()
      if (event.key === 'Enter' && pin.length === PIN_LENGTH) submit(pin)
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [press, backspace, pin, submit])

  return (
    <div className="grid h-full place-items-center overflow-y-auto px-4 py-8">
      <div className="w-full max-w-sm">
        <div className="mb-7 text-center">
          <div className="mx-auto mb-4 grid h-12 w-12 place-items-center rounded-xl bg-accent">
            <Lock className="h-5 w-5 text-white" aria-hidden />
          </div>
          <h1 className="text-2xl font-semibold tracking-tight">Content OS</h1>
          <p className="mt-1 text-sm text-muted">Enter your PIN to continue</p>
        </div>

        <div className="rounded-[var(--radius-card)] border border-line bg-panel p-5">
          <div
            className="mb-5 flex justify-center gap-2"
            role="status"
            aria-label={`${pin.length} of ${PIN_LENGTH} digits entered`}
          >
            {Array.from({ length: PIN_LENGTH }).map((_, index) => (
              <span
                key={index}
                className={cn(
                  'grid h-11 w-11 place-items-center rounded-lg border',
                  index < pin.length
                    ? 'border-accent bg-accent/10'
                    : 'border-line bg-panel-2',
                )}
              >
                {index < pin.length && <span className="h-2 w-2 rounded-full bg-accent" />}
              </span>
            ))}
          </div>

          <div className="grid grid-cols-3 gap-2">
            {['1', '2', '3', '4', '5', '6', '7', '8', '9'].map((digit) => (
              <PinKey key={digit} label={digit} onPress={() => press(digit)} />
            ))}
            <PinKey label="⌫" onPress={backspace} muted aria-label="Delete last digit">
              <Delete className="h-4 w-4" aria-hidden />
            </PinKey>
            <PinKey label="0" onPress={() => press('0')} />
            <button
              type="button"
              onClick={() => pin.length === PIN_LENGTH && submit(pin)}
              disabled={pin.length !== PIN_LENGTH || login.isPending}
              className="h-11 rounded-lg bg-accent text-sm font-medium text-white transition-opacity disabled:opacity-40"
            >
              {login.isPending ? (
                <Loader2 className="mx-auto h-4 w-4 animate-spin" aria-hidden />
              ) : (
                '→'
              )}
            </button>
          </div>

          <p className="mt-4 min-h-4 text-center text-[11px] text-muted" aria-live="polite">
            {error ?? 'Locked after 5 wrong attempts for 15 minutes.'}
          </p>
        </div>

        <p className="mt-5 text-center text-[11px] text-muted/70">
          Private. Single owner. No sign-up.
        </p>
      </div>
    </div>
  )
}

function PinKey({
  label,
  onPress,
  muted,
  children,
  ...rest
}: {
  label: string
  onPress: () => void
  muted?: boolean
  children?: React.ReactNode
} & React.AriaAttributes) {
  return (
    <button
      type="button"
      onClick={onPress}
      aria-label={rest['aria-label'] ?? label}
      className={cn(
        'grid h-11 place-items-center rounded-lg border border-line bg-panel-2 text-sm transition-colors hover:bg-foreground/5',
        muted && 'text-muted',
      )}
    >
      {children ?? label}
    </button>
  )
}
