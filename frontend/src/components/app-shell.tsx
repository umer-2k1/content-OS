import { createContext, useContext, useEffect, useMemo, useState } from 'react'
import { Link, Outlet, useRouterState } from '@tanstack/react-router'
import { Bell, Menu, Moon, Plus, Search, Sun } from 'lucide-react'
import { cn } from '@/lib/utils'
import { mainNav } from '@/lib/nav'
import { useTheme } from '@/lib/theme'
import { Button } from '@/components/ui/button'
import { SearchCommand } from '@/components/search-command'
import { AuthGate } from '@/features/auth/auth-gate'

/**
 * Responsive application shell: fixed sidebar on desktop, bottom bar on mobile.
 * The single `<Outlet />` is the only place route content renders.
 */
/** Pages publish a human label for the second breadcrumb slot. */
const BreadcrumbContext = createContext<{
  label: string | null
  setLabel: (label: string | null) => void
}>({ label: null, setLabel: () => {} })

export function AppShell() {
  const [label, setLabel] = useState<string | null>(null)
  const [searchOpen, setSearchOpen] = useState(false)

  // the label belongs to the page, so it is cleared whenever the route changes
  const pathname = useRouterState({ select: (s) => s.location.pathname })
  useEffect(() => setLabel(null), [pathname])

  const value = useMemo(() => ({ label, setLabel }), [label])

  return (
    <AuthGate>
      <BreadcrumbContext.Provider value={value}>
        <ShellBody searchOpen={searchOpen} onSearchOpenChange={setSearchOpen} />
      </BreadcrumbContext.Provider>
    </AuthGate>
  )
}

/** Call from a page to name the current record in the breadcrumb. */
export function useBreadcrumbLabel(label: string | null | undefined): void {
  const { setLabel } = useContext(BreadcrumbContext)
  useEffect(() => {
    setLabel(label?.trim() || null)
  }, [label, setLabel])
}

function ShellBody({
  searchOpen,
  onSearchOpenChange,
}: {
  searchOpen: boolean
  onSearchOpenChange: (open: boolean) => void
}) {
  const pathname = useRouterState({ select: (s) => s.location.pathname })
  const { theme, toggleTheme } = useTheme()

  // longest matching section wins, so /library/<id> still reads as Library
  const current = [...mainNav]
    .sort((a, b) => b.to.length - a.to.length)
    .find((item) => isSectionActive(item.to, pathname))
  const { label: pageLabel } = useContext(BreadcrumbContext)
  const nested = pageLabel ?? nestedLabel(current?.to, pathname)

  return (
    <div className="flex h-dvh overflow-hidden bg-background">
      {/* Desktop sidebar */}
      <aside className="no-scrollbar hidden h-full w-60 shrink-0 flex-col overflow-y-auto border-r border-line bg-panel-2/40 lg:flex">
        <div className="flex h-14 items-center gap-2 border-b border-line px-4">
          <div className="grid h-6 w-6 place-items-center rounded-md bg-accent text-[11px] font-bold text-white">
            C
          </div>
          <span className="text-sm font-semibold">Content OS</span>
        </div>

        <nav className="flex-1 space-y-0.5 p-2" aria-label="Main">
          {mainNav.slice(0, 4).map((item) => (
            <NavLink key={item.to} item={item} active={isSectionActive(item.to, pathname)} />
          ))}
          <div className="mx-2 my-2 h-px bg-line" />
          {mainNav.slice(4).map((item) => (
            <NavLink key={item.to} item={item} active={isSectionActive(item.to, pathname)} />
          ))}
        </nav>

        <div className="p-3">
          <div className="rounded-lg border border-line bg-panel p-3">
            <div className="flex items-center gap-2 text-[11px] text-muted">
              <span className="h-1.5 w-1.5 rounded-full bg-stage-ready" />
              Telegram bot
            </div>
            <Link
              to="/settings"
              className="mt-2 block rounded-md border border-line bg-panel-2 py-1.5 text-center text-[11px] hover:bg-foreground/5"
            >
              Check connection
            </Link>
          </div>
        </div>
      </aside>

      <div className="flex h-full min-w-0 flex-1 flex-col overflow-hidden">
        <header className="sticky top-0 z-10 flex h-14 shrink-0 items-center gap-3 border-b border-line bg-background/80 px-4 backdrop-blur sm:px-6">
          <Menu className="h-4 w-4 text-muted lg:hidden" aria-hidden />
          <nav aria-label="Breadcrumb" className="flex min-w-0 items-center gap-1.5 text-[13px]">
            {current ? (
              <Link to={current.to} className="truncate text-muted hover:text-foreground">
                {current.label}
              </Link>
            ) : (
              <span className="text-muted">Content OS</span>
            )}
            {nested ? (
              <>
                <span className="text-muted/50" aria-hidden>
                  /
                </span>
                <span aria-current="page" className="truncate font-medium text-foreground">
                  {nested}
                </span>
              </>
            ) : current ? (
              <span className="sr-only" aria-current="page">
                {current.label}
              </span>
            ) : null}
          </nav>

          <div className="ml-auto flex items-center gap-2">
            <button
              type="button"
              onClick={() => onSearchOpenChange(true)}
              className="hidden h-8 w-56 items-center gap-2 rounded-lg border border-line bg-panel-2 px-2.5 text-[12px] text-muted hover:text-foreground md:flex"
              aria-label="Search everything"
            >
              <Search className="h-3.5 w-3.5" aria-hidden />
              Search everything…
              <kbd className="ml-auto rounded border border-line px-1 text-[10px]">⌘K</kbd>
            </button>
            <Button size="sm">
              <Plus className="h-3.5 w-3.5" aria-hidden />
              Add
            </Button>
            <Button
              variant="outline"
              size="icon"
              onClick={toggleTheme}
              aria-label={theme === 'dark' ? 'Switch to light theme' : 'Switch to dark theme'}
              title={theme === 'dark' ? 'Light mode' : 'Dark mode'}
            >
              {theme === 'dark' ? (
                <Sun className="h-3.5 w-3.5" aria-hidden />
              ) : (
                <Moon className="h-3.5 w-3.5" aria-hidden />
              )}
            </Button>
            <Button variant="outline" size="icon" aria-label="Notifications">
              <Bell className="h-3.5 w-3.5" aria-hidden />
            </Button>
          </div>
        </header>

        <main className="min-h-0 min-w-0 flex-1 overflow-y-auto overscroll-contain">
          <div className="mx-auto w-full max-w-[1440px] p-4 pb-24 sm:p-6 lg:pb-8">
            <Outlet />
          </div>
        </main>

        <SearchCommand open={searchOpen} onOpenChange={onSearchOpenChange} />

        {/* Mobile bottom bar */}
        <nav
          className="fixed inset-x-0 bottom-0 z-20 flex items-center justify-around border-t border-line bg-panel/95 px-2 py-2 backdrop-blur lg:hidden"
          aria-label="Main"
        >
          {mainNav
            .filter((item) => item.primary)
            .map((item) => (
              <Link
                key={item.to}
                to={item.to}
                className={cn(
                  'flex min-h-11 min-w-11 flex-col items-center justify-center gap-0.5 text-[10px]',
                  isSectionActive(item.to, pathname) ? 'text-accent-soft' : 'text-muted',
                )}
              >
                <item.icon className="h-4 w-4" aria-hidden />
                {item.label}
              </Link>
            ))}
          <Link
            to="/settings"
            className="flex min-h-11 min-w-11 flex-col items-center justify-center gap-0.5 text-[10px] text-muted"
          >
            <Menu className="h-4 w-4" aria-hidden />
            More
          </Link>
        </nav>
      </div>
    </div>
  )
}

function NavLink({ item, active }: { item: (typeof mainNav)[number]; active: boolean }) {
  return (
    <Link
      to={item.to}
      aria-current={active ? 'page' : undefined}
      className={cn(
        'flex items-center gap-2.5 rounded-lg px-3 py-2 text-[13px] transition-colors',
        active ? 'bg-foreground/5 text-foreground' : 'text-muted hover:bg-foreground/5 hover:text-foreground',
      )}
    >
      <item.icon className={cn('h-4 w-4', active && 'text-accent-soft')} aria-hidden />
      {item.label}
    </Link>
  )
}


/** `/library` is active for `/library` and anything nested under it. */
function isSectionActive(to: string, pathname: string): boolean {
  if (to === '/') return pathname === '/'
  return pathname === to || pathname.startsWith(`${to}/`)
}

/**
 * Turns a nested path into a readable crumb. Ids cannot be resolved at the shell
 * level, so they are shortened rather than shown raw.
 */
function nestedLabel(section: string | undefined, pathname: string): string | null {
  if (!section || section === '/') return null
  const rest = pathname.slice(section.length).replace(/^\//, '')
  if (!rest) return null
  const segment = rest.split('/')[0]
  if (!segment) return null
  if (/^[0-9a-f]{8}-[0-9a-f]{4}/i.test(segment)) return 'Item'
  return segment.replace(/-/g, ' ')
}
