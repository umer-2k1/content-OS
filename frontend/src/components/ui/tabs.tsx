import { cn } from '@/lib/utils'

interface TabItem {
  value: string
  label: string
  count?: number
}

/**
 * Underlined tab bar. Focusable, keyboard reachable, and the active tab is marked
 * with `aria-selected` so it is not colour-only.
 */
export function Tabs({
  items,
  value,
  onChange,
  className,
}: {
  items: TabItem[]
  value: string
  onChange: (value: string) => void
  className?: string
}) {
  return (
    <div
      role="tablist"
      className={cn('no-scrollbar flex flex-wrap gap-x-1 border-b border-line', className)}
    >
      {items.map((item) => {
        const active = item.value === value
        return (
          <button
            key={item.value}
            role="tab"
            type="button"
            aria-selected={active}
            onClick={() => onChange(item.value)}
            className={cn(
              'relative -mb-px whitespace-nowrap border-b-2 px-2.5 py-2 text-[12.5px] transition-colors',
              'hover:text-foreground',
              active
                ? 'border-accent text-foreground'
                : 'border-transparent text-muted',
            )}
          >
            {item.label}
            {typeof item.count === 'number' ? (
              <span className="ml-1.5 text-[10.5px] text-muted t-num">{item.count}</span>
            ) : null}
          </button>
        )
      })}
    </div>
  )
}
