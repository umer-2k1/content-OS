import { createRootRoute, createRoute, createRouter } from '@tanstack/react-router'
import { AppShell } from '@/components/app-shell'
import { LoginPage } from '@/features/auth/login-page'
import { DashboardPage } from '@/features/dashboard/dashboard-page'
import { LibraryPage } from '@/features/library/library-page'
import { PlaceholderPage } from '@/features/placeholder-page'

const rootRoute = createRootRoute()

const loginRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: '/login',
  component: LoginPage,
})

/** Authenticated shell: the guard lives inside AppShell so every child inherits it. */
const shellRoute = createRoute({
  getParentRoute: () => rootRoute,
  id: 'shell',
  component: AppShell,
})

const dashboardRoute = createRoute({
  getParentRoute: () => shellRoute,
  path: '/',
  component: DashboardPage,
})

/**
 * Placeholder routes exist so navigation is real and testable before each
 * feature lands. Every one is replaced in its own phase.
 */
const placeholders = [
  {
    path: '/pipeline',
    title: 'Pipeline',
    description: 'Idea → Recorded → Editing → Ready → Published.',
  },
  { path: '/calendar', title: 'Calendar', description: 'Deadlines, schedules and published dates.' },
  { path: '/music', title: 'Music', description: 'Tracks you actually reuse.' },
  { path: '/creators', title: 'Creators', description: 'People worth studying, across platforms.' },
  { path: '/notes', title: 'Notes & learnings', description: 'What worked, what did not.' },
  { path: '/ai', title: 'AI & Models', description: 'Providers, catalogue and per-task routing.' },
  { path: '/settings', title: 'Settings', description: 'Accounts, PIN, devices and Telegram.' },
] as const

const placeholderRoutes = placeholders.map((item) =>
  createRoute({
    getParentRoute: () => shellRoute,
    path: item.path,
    component: () => <PlaceholderPage title={item.title} description={item.description} />,
  }),
)

const libraryRoute = createRoute({
  getParentRoute: () => shellRoute,
  path: '/library',
  component: LibraryPage,
})

const routeTree = rootRoute.addChildren([
  loginRoute,
  shellRoute.addChildren([dashboardRoute, libraryRoute, ...placeholderRoutes]),
])

export const router = createRouter({
  routeTree,
  defaultPreload: 'intent',
  scrollRestoration: true,
})

declare module '@tanstack/react-router' {
  interface Register {
    router: typeof router
  }
}
