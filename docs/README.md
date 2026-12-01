# Content OS — Documentation Index

This folder is the source of truth for **what** we build, **why**, and in **what order**.
Code does not start until the mockup and architecture in here are approved.

## Read in this order

| # | Document | Purpose |
|---|----------|---------|
| 01 | [01-vision.md](./01-vision.md) | Product scope, personas, what v1 is and is not |
| 02 | [02-architecture.md](./02-architecture.md) | Runtime topology, stack decisions, why each was chosen |
| 03 | [03-database.md](./03-database.md) | PostgreSQL schema, relations, enums, indexes |
| 04 | [04-api.md](./04-api.md) | REST surface, auth model, error contract, versioning |
| 05 | [05-ai-langgraph.md](./05-ai-langgraph.md) | Agent design, tools, graph states, memory |
| 06 | [06-telegram.md](./06-telegram.md) | Bot setup, webhook flow, conversation handling |
| 07 | [07-frontend.md](./07-frontend.md) | Routes, component tree, design system |
| 08 | [08-suggestions.md](./08-suggestions.md) | Extra features proposed beyond the brief, ranked |
| 09 | [09-roadmap.md](./09-roadmap.md) | 14 phases, deliverables, exit criteria |
| 10 | [10-commit-strategy.md](./10-commit-strategy.md) | How we reach 300+ meaningful commits |
| 11 | [11-risks.md](./11-risks.md) | Technical risks, limits, third-party dependencies |
| 12 | [12-open-questions.md](./12-open-questions.md) | Decisions I need from you before Phase 0 |

Feature specs live in [`specs/`](./specs). One file per buildable unit. A spec is
written **before** its code and committed on its own.

## Mockup

[`../mockups/index.html`](../mockups/index.html) — open it in a browser. Every screen,
desktop and mobile. This is what you approve before Phase 0 starts.

## Workflow

```
spec (docs/specs/NN-*.md)  →  review  →  implement (small commits)  →  verify  →  log
```

Nothing jumps from "idea" to "code". If a change is not in a spec, we write the spec
first, in its own commit.

## Environment variables

- Backend: `.env.example` (root) → copy to `.env`. Created and git-ignored already.
- Frontend: `frontend/.env.example` → copy to `frontend/.env`.
- Only `.env.example` files are committed. Real keys stay local and are pasted into `.env`.

Fill list and providers: see `.env.example` comments. Nothing starts until keys are present;
every key is optional except `DATABASE_URL`, `SECRET_KEY`, `ENCRYPTION_KEY`, `OWNER_PIN`.
