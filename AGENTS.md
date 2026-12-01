# AGENTS.md

Instructions for AI coding agents working in this project. This is the cross-tool
entry point: Codex, Cursor, GitHub Copilot, Gemini CLI, Aider, Zed, Windsurf, and
others read `AGENTS.md`. Claude Code reads `CLAUDE.md`, which imports this file, so
there is a single source of truth.

## What this is

A description of your project and the problem it solves.

This repository uses the **AI Genesis Kit** as a workflow layer and contains the
Next.js application in `web/`. Run application commands from that directory or
with `npm --prefix web` from the repository root.

New here? `README.md` explains the whole workflow.

## Read these for full context

- `ai-genesis-kit/context/project-overview.md` - the project's source of truth
- `ai-genesis-kit/context/coding-standards.md` - conventions to follow
- `ai-genesis-kit/context/ai-interaction.md` - how to work with the user on this project
- `ai-genesis-kit/context/current-feature.md` - the one feature, fix, or rollback being built right now

## Workflow

Build one feature, fix, or rollback at a time, behind review gates. Each step's instructions
are plain markdown skills any capable agent can read and follow. The workflow is
exposed through tool-specific adapters:

- Codex: `.agents/skills/<skill>/SKILL.md`
- Claude Code: `.claude/skills/<skill>/SKILL.md`

Unused adapters can be removed. Codex-only projects can delete `CLAUDE.md` and
`.claude/`. Claude Code-only projects can delete `.agents/`, but should keep
`AGENTS.md` because `CLAUDE.md` imports it.

When changing shared workflow behavior, update the matching skill in both
adapter folders so Codex and Claude Code stay aligned.

Core skills:

- `onboard` - tune commands, standards, visibility, ignore rules, and tool adapters after overlaying the AI Genesis Kit onto a freshly scaffolded or early project
- `doctor` - read-only AI Genesis Kit health check for setup, adapters, plans, overview freshness, and workflow drift
- `adopt` - bootstrap the AI Genesis Kit into an existing brownfield app with shipped features
- `overview` - distill the two planning docs into `ai-genesis-kit/context/project-overview.md`
- `brief` - read-only briefing on an upcoming build-plan feature (scope, dependencies, size) before you spec it
- `feature` - turn a build-plan item into a spec, or propose a reviewed plan addition for a genuinely new feature
- `debug` - reproduce and isolate a failure without editing code, then hand the evidence to `fix` or `implement`
- `fix` - document an ad-hoc bug or change into `ai-genesis-kit/context/current-feature.md`
- `tests` - add or normalize unit testing and turn on the test gate
- `ci` - explicitly set up one project-specific Verify command and matching automatic GitHub checks
- `implement` - build the current spec one small, reviewed step at a time
- `check` - prove the current spec against the running app
- `try` - read-only manual review guide: where to go, what to click, what to expect
- `audit` - branch-aware or full-project review across all concerns or a focused quality, security, performance, or tests lens; records findings with durable IDs and statuses in `ai-genesis-kit/context/findings.md`, where open or fixed P0/P1 findings block `complete`
- `rollback` - plan a safe reversal of a completed feature from its archive and exact git commit, with later-dependency review before code changes
- `complete` - run the final safety pass, log features, fixes, or rollbacks under `ai-genesis-kit/history/`, then merge with approval
- `release` - optional Render or Vercel deployment readiness, local config, env review, and smoke-test planning
- `prototype` - optional, pre-build static mockups to lock the look
- `status` - read-only progress summary, workflow drift warning, and suggested next action

In Codex, invoke these as skills (`$onboard`, `$overview`, `$feature`,
`$implement`, and so on) or ask naturally, such as "run the overview." In Claude
Code, use the slash commands (`/onboard`, `/overview`, `/feature`, and so on). In
tools without native skills, follow the matching `SKILL.md` manually. The
conventions in `ai-genesis-kit/context/` apply however a step is invoked.

Optional explicit-only skill: `autopilot` can run one bounded spec/build/check
and targeted-audit pass when directly invoked. It may create checkpoint commits
on the feature or fix branch after passing steps, repair confirmed P0/P1 findings
within scope, and rerun affected checks. It stops before `/complete`, merge, push,
deploy, or destructive actions.

Deployment is also explicit. `/release` can prepare local Render or Vercel config
and run readiness checks, but it must stop before deploy, remote service changes,
push, or publish unless the user gives a separate yes in the current chat.

## Automatic verification

Automatic GitHub checks are a separate explicit setup. `/onboard` and `/adopt`
only report existing checks and point to `/ci` or `$ci` when none exist. Running
`/ci` inspects the real project and defines one `Verify` command from checks that
already exist. Use this order when available: typecheck, tests, then build. Never
invent a test runner or another check just to fill the command.

For JavaScript and TypeScript projects, prefer a package script such as `verify`
and use the detected package manager. For other stacks, use the native task
runner or exact combined command. Record the exact command under Commands below.

The optional `.github/workflows/verify.yml` must run that same command for pull
requests and pushes to the default branch. Preserve existing workflows, use the
project's real runtime and install command, and grant only `contents: read` by
default. This setup does not add local git hooks, coverage, browser tests,
security scans, or version matrices. Those remain later project choices.

GitHub branch protection or a ruleset can require the check after the repository
is pushed, but that is a separate remote setting. Missing automatic GitHub
checks do not make the AI Genesis Kit unusable.

## Commands

Backend (`backend/`, Python 3.12, `venv` + `pip`):

- Install: `cd backend && python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt`
- Migrate: `cd backend && .venv/bin/alembic upgrade head`
- API: `cd backend && .venv/bin/uvicorn app.main:app --reload --port 8000`
- Worker: `cd backend && .venv/bin/python -m app.jobs.worker`
- Lint: `cd backend && .venv/bin/ruff check app tests`
- Tests: `cd backend && .venv/bin/python -m pytest -q`

Frontend (`frontend/`, Vite + React + TypeScript, pnpm):

- Install: `cd frontend && pnpm install`
- Dev: `cd frontend && pnpm run dev` (http://localhost:5173)
- Build: `cd frontend && pnpm run build`
- Typecheck: `cd frontend && pnpm run typecheck`

Verify (what CI runs):

```
cd backend && .venv/bin/ruff check app tests && .venv/bin/python -m pytest -q
cd frontend && pnpm run build
```

## Automatic verification

Automatic GitHub checks are a separate explicit setup. `/onboard` and `/adopt`
only report existing checks and point to `/ci` or `$ci` when none exist. Running
`/ci` inspects the real project and defines one `Verify` command from checks that
already exist. Use this order when available: typecheck, tests, then build. Never
invent a test runner or another check just to fill the command.

For JavaScript and TypeScript projects, prefer a package script such as `verify`
and use the detected package manager. For other stacks, use the native task
runner or exact combined command. Record the exact command under Commands below.

The optional `.github/workflows/verify.yml` must run that same command for pull
requests and pushes to the default branch. Preserve existing workflows, use the
project's real runtime and install command, and grant only `contents: read` by
default. This setup does not add local git hooks, coverage, browser tests,
security scans, or version matrices. Those remain later project choices.

GitHub branch protection or a ruleset can require the check after the repository
is pushed, but that is a separate remote setting. Missing automatic GitHub
checks do not make the AI Genesis Kit unusable.

## Commands

For the Next.js application in `web/`.

- Dev server: `npm --prefix web run dev` (http://localhost:3000)
- Build: `npm --prefix web run build`
- Sandbox build fallback: `npm --prefix web run build -- --webpack`
- Production server: `npm --prefix web run start`
- Lint: `npm --prefix web run lint`

Testing is opt-in. If this project does not already have a unit test runner, run
`/tests` or `$tests` to add one and update this section with the real test
commands.
