# 10 — Commit Strategy (300+ Commits)

The goal is not a commit count. The goal is a history where **every commit is one
reviewable idea**, so any regression is a single `git revert` and any decision is one
`git log --follow` away. 300+ falls out of that discipline across 14 phases.

## Rules

1. One logical change per commit. If the message needs "and", split it.
2. Conventional prefixes only: `feat: fix: docs: test: chore: refactor: perf: style: build: ci:`.
3. Body explains **why**, not what. The diff already says what.
4. Every commit builds. No "wip", no "fix build", no "oops".
5. Tests land with the code they test, in the same commit or the one immediately after.
6. Spec commit precedes implementation commit. Always.
7. Migrations are their own commit, never bundled with feature code.
8. Attribution to `umermemon4648@gmail.com` (already configured).
9. Push in small batches — several times per phase, not once at the end.
10. No `--amend` after push; fix forward with a follow-up commit.

## Commit shapes

```
docs(spec): spec 03 content library and filters

Why: library is the first screen with real data; filters must be
URL-driven so a filtered view is shareable and back-button safe.

feat(api): content list endpoint with stage, priority and tag filters
test(api): content list filter combinations
feat(web): FilterBar component driven by URL search params
feat(web): library grid with skeleton and empty states
refactor(web): extract ContentCard from library grid
```

## Target counts per phase

| Phase | Commits | What generates them |
| --- | --- | --- |
| 0 Foundation | 28 | repo scaffold, backend skeleton, config, logging, health, alembic init, CI, frontend scaffold, shadcn init, tokens, layout, api client, verify gate |
| 1 Auth & shell | 24 | schema, migration, PIN hashing, token service, endpoints, lockout, tests, login UI, guards, device list, logout |
| 2 Content core | 30 | models, migration, schemas, service, 6 endpoints, tag system, filters, 4 UI components, detail page, empty/error states |
| 3 Capture pipeline | 32 | job table, worker, claim logic, scrapers (IG/YT), normalizer, storage upload, AI extract graph, prompt, schema validation, retry, dedupe, tests, UI retry |
| 4 Telegram + agent | 34 | webhook, security, idempotency, allowlist, sender, card formatter, buttons, callback handler, graph nodes, 8 tools, disambiguation, tests |
| 5 Pipeline board | 22 | reorder endpoint, position column, kanban components, dnd wiring, optimistic updates, undo, keyboard moves, mobile scroll |
| 6 Publishing targets | 18 | accounts model/API/UI, targets model/API, state transitions, dots on cards, published URL handling |
| 7 Calendar | 22 | calendar endpoint, reminders table, FullCalendar integration, month/week/day views, drag reschedule, timezone tests |
| 8 Music | 20 | model, migration, CRUD, enrichment, moods/tags, usage links, grid UI, detail UI |
| 9 Creators | 18 | models, profiles, CRUD, niche filters, tabs UI, detail UI |
| 10 Notes | 22 | model, markdown editor, attachments, links, categories, search integration |
| 11 AI settings | 24 | provider model, encryption, sync jobs, catalogue UI, routing UI, test connectivity, key masking |
| 12 Search | 20 | unified endpoint, tsvector indexes, trigram, palette UI, Qdrant indexing, semantic toggle |
| 13 Analytics & reminders | 22 | stats endpoints, charts, digest job, quiet hours, stale nudges, usage table, cost view |
| 14 Polish & release | 24 | mobile pass, a11y fixes, PWA, error boundaries, deploy configs, runbooks, HANDOFF, cleanup |
| **Total** | **360** | ≈ 26/phase average |

## Per-phase rhythm

```
1  docs(spec): phase N specs
2  chore/build: scaffolding or dependency for the phase
3  feat(db): models + migration
4  feat(api): endpoints (1 commit each)
5  test(api): route + service tests
6  feat(web): components (1 commit each)
7  feat(web): page wiring
8  test(web): component/integration tests
9  fix: issues found in manual walkthrough
10 docs: phase log + HANDOFF update
11 chore: log feature in history/
```

Steps 3–8 naturally produce 20–35 commits per phase.

## Branching

```
main            protected, always deployable
phase/N-name    one branch per phase
spec/N-name     optional, for doc-only review
```

Merge with `--no-ff` so each phase is one visible merge node, keeping per-commit history
intact underneath.

## Anti-patterns (explicitly banned)

- Padding commits with whitespace/reformatting to hit a number.
- Committing generated files, `.env`, `node_modules`, or lockfile churn.
- "checkpoint" commits with no message on `main` (allowed on a private phase branch, then
  squashed before merge).
- Batched 40-file commits.

## Tracking

`docs/history/phases.md` records: phase, commit range, exit criteria met, notes. Reviewed at
each phase boundary so the count is real, not claimed.
