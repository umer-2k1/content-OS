import { Suspense, lazy } from 'react'
import { createRootRoute, createRoute, createRouter } from '@tanstack/react-router'
import { Loader2 } from 'lucide-react'
import { AppShell } from '@/components/app-shell'
import { LoginPage } from '@/features/auth/login-page'
import { DashboardPage } from '@/features/dashboard/dashboard-page'
import { AiPage } from '@/features/ai/ai-page'
import { AnalyticsPage } from '@/features/analytics/analytics-page'
import { CreatorsPage } from '@/features/creators/creators-page'
import { ContentDetailPage } from '@/features/library/content-detail-page'
import { LibraryPage } from '@/features/library/library-page'
import { MusicPage } from '@/features/music/music-page'
import { PipelinePage } from '@/features/pipeline/pipeline-page'
import { SettingsPage } from '@/features/settings/settings-page'

// The editor bundle (Lexical) is heavy; it only loads when Notes is opened.
const HooksPage = lazy(() =>
  import('@/features/hooks/hooks-page').then((module) => ({ default: module.HooksPage })),
)

const NotesPage = lazy(() =>
  import('@/features/notes/notes-page').then((module) => ({ default: module.NotesPage })),
)

const CalendarPage = lazy(() =>
  import('@/features/calendar/calendar-page').then((module) => ({ default: module.CalendarPage })),
)

function CalendarRoute() {
  return (
    <Suspense
      fallback={
        <div className="grid min-h-40 place-items-center">
          <Loader2 className="h-4 w-4 animate-spin text-muted" aria-label="Loading calendar" />
        </div>
      }
    >
      <CalendarPage />
    </Suspense>
  )
}

function HooksRoute() {
  return (
    <Suspense
      fallback={
        <div className="grid min-h-40 place-items-center">
          <Loader2 className="h-4 w-4 animate-spin text-muted" aria-label="Loading hooks" />
        </div>
      }
    >
      <HooksPage />
    </Suspense>
  )
}

function NotesRoute() {
  return (
    <Suspense
      fallback={
        <div className="grid min-h-40 place-items-center">
          <Loader2 className="h-4 w-4 animate-spin text-muted" aria-label="Loading editor" />
        </div>
      }
    >
      <NotesPage />
    </Suspense>
  )
}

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
const pageRoutes = [
  { path: '/library', component: LibraryPage },
  { path: '/pipeline', component: PipelinePage },
  { path: '/calendar', component: CalendarRoute },
  { path: '/music', component: MusicPage },
  { path: '/creators', component: CreatorsPage },
  { path: '/notes', component: NotesRoute },
  { path: '/hooks', component: HooksRoute },
  { path: '/ai', component: AiPage },
  { path: '/analytics', component: AnalyticsPage },
  { path: '/settings', component: SettingsPage },
] as const

const pageRouteTree = pageRoutes.map((route) =>
  createRoute({ getParentRoute: () => shellRoute, path: route.path, component: route.component }),
)

const contentDetailRoute = createRoute({
  getParentRoute: () => shellRoute,
  path: '/library/$itemId',
  component: ContentDetailPage,
})

const routeTree = rootRoute.addChildren([
  loginRoute,
  shellRoute.addChildren([dashboardRoute, contentDetailRoute, ...pageRouteTree]),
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
