import { createRootRoute, createRoute, createRouter } from '@tanstack/react-router'
import { AppShell } from '@/components/app-shell'
import { DashboardPage } from '@/features/dashboard/dashboard-page'
import { PlaceholderPage } from '@/features/placeholder-page'

const rootRoute = createRootRoute({ component: AppShell })

const dashboardRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: '/',
  component: DashboardPage,
})

/**
 * Placeholder routes exist so navigation is real and testable before each
 * feature lands. Every one is replaced in its own phase.
 */
const placeholders = [
  { path: '/library', title: 'Library', description: 'Every saved reference, filterable.' },
  { path: '/pipeline', title: 'Pipeline', description: 'Idea → Recorded → Editing → Ready → Published.' },
  { path: '/calendar', title: 'Calendar', description: 'Deadlines, schedules and published dates.' },
  { path: '/music', title: 'Music', description: 'Tracks you actually reuse.' },
  { path: '/creators', title: 'Creators', description: 'People worth studying, across platforms.' },
  { path: '/notes', title: 'Notes & learnings', description: 'What worked, what did not.' },
  { path: '/ai', title: 'AI & Models', description: 'Providers, catalogue and per-task routing.' },
  { path: '/settings', title: 'Settings', description: 'Accounts, PIN, devices and Telegram.' },
] as const

const placeholderRoutes = placeholders.map((item) =>
  createRoute({
    getParentRoute: () => rootRoute,
    path: item.path,
    component: () => <PlaceholderPage title={item.title} description={item.description} />,
  }),
)

const routeTree = rootRoute.addChildren([dashboardRoute, ...placeholderRoutes])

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
