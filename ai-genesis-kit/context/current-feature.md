# Private Owner Access and App Shell

**Type:** Feature
**Build-plan item:** 1. Private owner access and app shell

## Goal

Provide Umer with a private Supabase-authenticated entry point and a responsive Content OS dashboard shell that future Reel workflow features can extend.

## Out of Scope

Reel records, channels, Telegram integrations, workflow queues, search, MCP, and public account registration.

## Build Steps

- [ ] 1. **Supabase configuration** - add the Supabase SSR dependencies, typed browser and server client factories, session-refresh proxy, and a committed environment-variable example.
  **Done when:** the application has one server-only and one browser-safe client path, protected routes redirect unauthenticated visitors to `/login`, and secrets are not committed.

- [ ] 2. **Owner login and sign-out** - implement a password login form, authenticated redirect to the dashboard, visible error feedback, and a server-side sign-out action.
  **Done when:** Supabase credentials can establish and clear a session without exposing a public sign-up path.

- [ ] 3. **Content OS dashboard shell** - replace the starter page with the responsive private application layout, navigation for the four workflow stages, user controls, and empty-state workspace panels.
  **Done when:** an authenticated user sees a usable, responsive operational shell with no dependency on Reel data that has not been built yet.

- [ ] 4. **Feature verification** - validate static checks and production compilation.
  **Done when:** `npm --prefix web run lint` and `npm --prefix web run build -- --webpack` pass; manual verification covers redirect, login, dashboard, and sign-out once Supabase credentials are configured.

## Testing

No unit-test runner is configured. This feature is primarily authentication integration and UI, so verification uses lint, the webpack production build, and manual browser evidence after Supabase environment variables are provided.

## Verify

`npm --prefix web run lint`
`npm --prefix web run build -- --webpack`
