import { Link, Outlet, useRouterState } from '@tanstack/react-router'
import { Bell, Menu, Moon, Plus, Search, Sun } from 'lucide-react'
import { cn } from '@/lib/utils'
import { mainNav } from '@/lib/nav'
import { useTheme } from '@/lib/theme'
import { Button } from '@/components/ui/button'
import { AuthGate } from '@/features/auth/auth-gate'

/**
 * Responsive application shell: fixed sidebar on desktop, bottom bar on mobile.
 * The single `<Outlet />` is the only place route content renders.
 */
export function AppShell() {
  return (
    <AuthGate>
      <ShellBody />
    </AuthGate>
  )
}

function ShellBody() {
  const pathname = useRouterState({ select: (s) => s.location.pathname })
  const { theme, toggleTheme } = useTheme()
  const current = mainNav.find((item) => item.to === pathname)

  return (
    <div className="flex h-dvh overflow-hidden bg-background">
      {/* Desktop sidebar */}
      <aside className="hidden h-full w-60 shrink-0 flex-col overflow-y-auto border-r border-line bg-panel-2/40 lg:flex">
        <div className="flex h-14 items-center gap-2 border-b border-line px-4">
          <div className="grid h-6 w-6 place-items-center rounded-md bg-accent text-[11px] font-bold text-white">
            C
          </div>
          <span className="text-sm font-semibold">Content OS</span>
        </div>

        <nav className="flex-1 space-y-0.5 p-2" aria-label="Main">
          {mainNav.slice(0, 4).map((item) => (
            <NavLink key={item.to} item={item} active={pathname === item.to} />
          ))}
          <div className="mx-2 my-2 h-px bg-line" />
          {mainNav.slice(4).map((item) => (
            <NavLink key={item.to} item={item} active={pathname === item.to} />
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
          <span className="truncate text-[13px] text-muted">{current?.label ?? 'Content OS'}</span>

          <div className="ml-auto flex items-center gap-2">
            <div className="hidden h-8 w-56 items-center gap-2 rounded-lg border border-line bg-panel-2 px-2.5 text-[12px] text-muted md:flex">
              <Search className="h-3.5 w-3.5" aria-hidden />
              Search everything…
              <kbd className="ml-auto rounded border border-line px-1 text-[10px]">⌘K</kbd>
            </div>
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
                  pathname === item.to ? 'text-accent-soft' : 'text-muted',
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
