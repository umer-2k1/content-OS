# 07 — Frontend Plan

## Routes

```
/                          Dashboard
/login                     PIN entry (only unauthenticated route)

/library                   Content library (list + filters + search)
/library/:id               Content detail (the context page)
/pipeline                  Kanban board
/calendar                  Month / week / day
/music                     Music library
/music/:id                 Track detail
/creators                  Creators library (tabs per platform)
/creators/:id              Creator detail
/notes                     Notes & learnings
/notes/:id                 Note editor
/ai                        AI & models (providers, catalogue, per-task selection, test)
/settings                  Accounts, timezone, PIN, devices, notifications
/settings/accounts         Social accounts (IG/YT destinations)
```

Search is not a page — it is a command palette (`⌘K` / search icon on mobile) plus a filter
bar on `/library`.

## App shell

```
┌──────────────┬──────────────────────────────────────────┐
│  Sidebar     │  Topbar: breadcrumb · ⌘K · quick add ·   │
│  (240px)     │          notifications · avatar          │
│              ├──────────────────────────────────────────┤
│  Dashboard   │                                          │
│  Library     │            Route content                 │
│  Pipeline    │                                          │
│  Calendar    │                                          │
│  Music       │                                          │
│  Creators    │                                          │
│  Notes       │                                          │
│  AI          │                                          │
│  Settings    │                                          │
└──────────────┴──────────────────────────────────────────┘
```

Mobile: sidebar becomes a bottom tab bar with 5 slots —
`Home · Library · Pipeline(+) · Calendar · More`.
"More" opens a sheet with Music, Creators, Notes, AI, Settings.
A floating `+` opens the quick-add sheet (paste URL / write idea / add track / add creator /
add note).

## Screen briefs

### Dashboard (`/`)
- 4 stat cards: In pipeline, Due today, Overdue, Published this month.
- "Needs attention" — overdue + urgent, max 5 rows.
- "Continue" — last 4 opened items.
- Stage strip: counts per stage, click → filtered library.
- Optional AI digest: one short paragraph ("3 cards are stuck in Editing for 8+ days").

### Library (`/library`)
- Toolbar: search input, stage chips, priority, platform, tag multi-select, sort, view
  toggle (grid/list).
- Cards: thumbnail 4:5, title, creator, platform badge, stage pill, priority dot, due date,
  platform publish dots (IG/YT).
- Infinite scroll, skeleton loaders, empty state with "Add your first reference".
- Bulk select → move stage, set priority, archive.

### Content detail (`/library/:id`)
Two columns on desktop, stacked on mobile.

Left: thumbnail, source link, creator, caption, AI metadata (title / summary / hook /
concept / adaptation) each editable inline, tags, notes.

Right: stage selector + history timeline, priority, due date, scheduled date, publish
targets list (per account: state + date + URL), linked music, linked notes.

Top actions: `Retry AI` (if failed), `Open original`, `Archive`.

### Pipeline (`/pipeline`)
- 5 columns: Idea · Recorded · Editing · Ready · Published.
- Draggable cards (dnd-kit), keyboard move via `←/→` + `Enter` menu.
- Column header: count, "+ add".
- Mobile: horizontal snap-scroll columns.
- Drop writes optimistically, rolls back on error, toast with undo.

### Calendar (`/calendar`)
- Month / Week / Day toggle, today button, prev/next.
- Chips colour-coded by priority; icon distinguishes due vs scheduled vs published.
- Click day → day sheet; click chip → detail.
- Drag a chip to another day = reschedule (phase 7).

### Music (`/music`)
- Grid of artwork tiles with title/artist/mood; favorite star.
- Filter by genre, mood, tag, favorite.
- Detail: artwork, source link, usage notes, "used in" content list, rating.

### Creators (`/creators`)
- Tabs: All · Instagram · YouTube · Twitter/X.
- Card: avatar, name, niche, handles with platform icons (clickable), notes preview.
- Detail: profiles with copy-link buttons, niche, notes, tagged content.

### Notes (`/notes`)
- Two-pane on desktop (list + editor), stacked on mobile.
- Markdown editor with preview, category, tags, pin, attachments.
- "Link to content" picker (searchable).

### AI (`/ai`)
- Providers: card per provider with status dot, test button, masked key, enable toggle.
- Catalogue: searchable table (name, provider, context window, free/paid, tools, vision),
  sync button with "last synced".
- Task routing: dropdowns for Default / Capture / Chat / Embedding.
- Playground: one-line test prompt showing model + latency + tokens.

### Settings (`/settings`)
- Social accounts CRUD (the publish destinations).
- Timezone, week start.
- PIN change, active devices with revoke.
- Telegram status: bot username, webhook health, allowed chats.

## Component inventory (shadcn)

`button card input textarea select badge tabs dialog sheet dropdown-menu popover tooltip
toast sonner avatar checkbox radio-group switch slider separator skeleton table command
calendar form label scroll-area resizable collapsible progress alert alert-dialog
breadcrumb sidebar`

App-specific compositions built on those:
`StageBadge · PriorityDot · PlatformIcon · ContentCard · ContentCardGrid ·
PublishTargetRow · StageTimeline · KanbanColumn · KanbanCard · CalendarChip ·
FilterBar · SearchCommand · QuickAddSheet · EmptyState · StatCard · MarkdownEditor ·
TagPicker · ModelPicker · ProviderCard · MobileTabBar`

## Design tokens

Dark-first, shadcn default zinc base with one accent. Tokens live in `index.css` as CSS
variables only — no separate stylesheets.

```
--background  near-black (dark) / near-white (light)
--foreground  high contrast
--accent      single brand hue, used for primary actions and active nav
--stage-*     5 stage colours (idea grey, recorded blue, editing amber, ready green,
              published violet)
--priority-*  low grey, medium blue, high amber, urgent red
```

Rules: no colour-only meaning (always paired with a label or icon), 4px spacing scale,
rounded-xl cards, 1px borders, no heavy shadows, 150ms transitions.

## Accessibility

- Keyboard: every action reachable; kanban move without drag.
- Focus rings never removed.
- Contrast ≥ 4.5:1 for text.
- Tap targets ≥ 44px on mobile.
- `aria-live` for toast + optimistic updates.

## State

| Concern | Tool |
| --- | --- |
| Server data | TanStack Query (query keys per domain, 30 s stale) |
| Filters | URL search params (shareable, back-button safe) |
| UI toggles | Zustand slice per shell concern |
| Forms | react-hook-form + zod |
| Auth | Context + `/auth/me` query, 401 → redirect |

## Performance targets

- Route JS ≤ 180 KB gzip initial.
- Library grid virtualised beyond 200 cards.
- Images: `loading=lazy`, fixed aspect ratio boxes, R2 URLs with width params.
- Lighthouse mobile ≥ 90 on Dashboard and Library.

## PWA (phase 14)

`vite-plugin-pwa`: installable, offline shell, cached last-viewed library page, share-target
so a shared Reel from the phone can be sent to the app as a fallback to Telegram.
