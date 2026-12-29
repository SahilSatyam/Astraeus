# Onboarding Guide

Status tags are defined in [architecture-overview.md](architecture-overview.md).

## What Astraeus Is

A **Local-First Interactive `cvxpy` Constraint & Portfolio Stress-Test Studio**. You import private holdings, change constraints, and see exactly why a convex optimization is feasible or not, how the portfolio behaves under historical crisis scenarios, and what risk and attribution it carries. It is strictly analysis-only: no orders, no brokers, no live or paper trading (`INV-1`).

Read these first, in order:

1. [ADR-0002](adr/0002-cvxpy-constraint-stress-studio-pivot.md) for the decision and scope.
2. [architecture-overview.md](architecture-overview.md) for topology and epic status.
3. `_bmad-output/initiative-astraeus-v1/arch-spine-astraeus-v1/arch-spine-astraeus-v1.md` for the binding rules (`AD-1`..`AD-7`, `INV-1`..`INV-7`).

## Milestone Status

| Epic | What it delivers | State |
|------|------------------|-------|
| E01 | Security, contracts, pruning, truthful CI | Stories 1 and 2 merged; Story 3 (pruning, image diet, CI gate) not done |
| E02 | Zero-key PIT market data and universe | Not started |
| E03 | Portfolio and `cvxpy` risk studio | Not started. `libs/portfolio` exists as a tested library with no API routes. |
| E05 | Single-command ops and `READ_ONLY_DEMO` | Demo guard middleware live; compose, Caddy, backup work not started |
| E04 | Backtest and regime lab | `[Deferred]` post-v1 |

Build order: E01 → E02 → E03 → E05.

## Zero-Key Local Setup

Target: 5 minutes or less from clone to a seeded Data Health view (`OKR-1`). Today this takes a few manual steps because auto-seed is `(Planned — E02)`.

### Prerequisites

| Tool | Version |
|------|---------|
| Python | 3.14.7 (`.python-version`), managed by `uv` |
| `uv` | 0.12.17 |
| Docker Desktop (or Engine) | Current |
| Node.js | 20 or newer, for `apps/web` |
| `make` | Any |

Python tools are not on the global path. Always run them through `uv run`.

### Steps

```bash
git clone <repo> && cd Astraeus
make bootstrap                      # copies .env, runs uv sync, installs pre-commit
make dev                            # builds api and workers images, starts infrastructure, smoke test
make backfill SYMBOLS=SPY,AAPL,MSFT START=2024-01-01 END=2024-12-31   # zero-key Yahoo seed
cd apps/web && npm ci --legacy-peer-deps && npm run dev
```

Then open the web app, sign in, and open **Data Health**. The API is at `http://localhost:8000` (`/docs` for OpenAPI). The web app does not call it directly; it uses `/api/proxy/*`.

`make dev` currently also starts legacy services that v1 removes. That is expected until E01 Story 3 and E05.

## Repository Map

| Path | Contents |
|------|----------|
| `apps/api/astraeus_api/` | FastAPI app, middleware, routes |
| `apps/web/src/app/` | Next.js routes and the BFF proxy |
| `apps/workers/astraeus_workers/` | Batch jobs (to become the one-shot seed) |
| `libs/portfolio/astraeus_portfolio/` | The core engine: optimizers, constraints, stress, risk, attribution, reporting |
| `libs/marketdata`, `libs/universe`, `libs/features` | Point-in-time data |
| `libs/{config,auth,contracts,domain,db,observability}` | Shared platform code |
| `infra/docker/` | Compose files, Caddy, Postgres init, dashboards |
| `_bmad-output/initiative-astraeus-v1/` | PRD, architecture spine, research, epics |
| `docs/` | This documentation. `docs/archive/` holds retired documents. |
| `company/decisions/` | Founder decisions, including the analysis-only scope |

Modules slated for removal (`agent_runtime`, `recommender`, `ensemble`, `rag`, `nlp`, `altdata`, `entities`) and frozen modules (`strategy`, `regime`) are listed in [system-components.md](system-components.md). Do not build on them.

## Verification Suite

Run before opening a PR:

```bash
uv run ruff check .
uv run ruff format --check .
uv run mypy apps libs
uv run python scripts/import_audit.py
uv run python scripts/env-lint.py
uv run pytest                       # full suite; `make test` runs only the unit-marked subset
```

Integration tests need Postgres/TimescaleDB running: `uv run pytest -m integration`.

Web (from `apps/web/`):

```bash
npm ci --legacy-peer-deps
npm test                            # vitest
npm run lint                        # eslint
./node_modules/.bin/tsc --noEmit --incremental false
npm run build                       # next build
npm run test:e2e                    # Playwright
```

CI today runs `ruff`, `mypy`, `pytest -m unit`, an integration job, `import_audit.py`, and `env-lint.py`. It does not run the full Python suite or any web checks yet (E01 Story 3).

## Conventions to Know

- **Branches and commits:** feature branch off `main`, squash merge, Conventional Commits (`feat`, `fix`, `chore`, `refactor`, `docs`, `test`, `ci`, `infra`), subject under 70 characters.
- **ADR required** before changing a top-level dependency, naming convention, error or logging schema, or top-level directory (`.github/workflows/adr-check.yml`).
- **Environment enum:** `local`, `ci`, `staging`, `prod`. Never `production`.
- **Routes are unprefixed** (`/md`, `/features`, `/portfolio`). Caddy strips `/api/v1/*`.
- **Browser API calls** go through `/api/proxy/*` only.
- **Run Alembic from `libs/db/`.**
- **Never** place `datetime`, `date`, or `Decimal` under `if TYPE_CHECKING:` in `libs/contracts` (`AD-6`).
- **Raw solver status** is surfaced, never replaced with fallback weights (`INV-5`).
- **Point in time:** pair `event_ts` with `knowledge_ts` and exclude `knowledge_ts > as_of` (`INV-2`).
- Add every new `libs/config` setting to `.env.example`.

## Pruned / Non-Goals

Order execution, multi-agent workflows, NLP and RAG, streaming, and the cache and object-store services are `[Pruned / Removed]`. Do not propose them in new work without a new ADR.
