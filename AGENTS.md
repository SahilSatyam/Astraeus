<!-- bmad:context -->
<!-- Verified 2026-12-05 against f18e98a. Managed by bmad-project-context; edits inside this block are replaced on refresh. Keep anything you want preserved outside the markers. -->

## Astraeus

Local-first quantitative research and portfolio risk workbench (`apps/api` FastAPI, `apps/workers` batch CLI, `apps/web` Next.js 16 + Tailwind 4, and 19 `libs/*` packages on PostgreSQL 16 + TimescaleDB). Python 3.14 (`uv` workspace) and TypeScript/React. Planning, PRD, architecture spine, and epics live in `_bmad-output/initiative-astraeus-v1/`; architecture and ops guides live in `docs/`.

## Policy

- Keep the platform strictly analysis-only (`company/decisions/2026-12-05-analysis-only-scope.md`): never add order submission, broker credentials, OMS, or live/paper trade routing; route only analytical outputs.
- Work on feature branches off `main` and squash merge using Conventional Commits (`feat|fix|chore|refactor|docs|test|ci|infra`, subject under 70 chars; `CONTRIBUTING.md`).
- Write an ADR under `docs/adr/NNNN-*.md` with `**Status**: proposed|accepted|...` (enforced by `.github/workflows/adr-check.yml`) before changing a top-level dependency, naming convention, error/logging schema, or top-level directory (`CONTRIBUTING.md`).
- Never commit secrets or `.env` / `.env.prod`; add every new `libs/config` `BaseSettings` field to `.env.example` (verified by `scripts/env-lint.py` and `gitleaks`).

## Where things are

- API service: `apps/api/astraeus_api/`; batch jobs: `apps/workers/`; Next.js app and BFF proxy: `apps/web/src/`.
- Pure domain types: `libs/domain/`; shared Pydantic DTOs: `libs/contracts/`; settings: `libs/config/`; async DB engine and migrations: `libs/db/`; `cvxpy` portfolio/risk engine: `libs/portfolio/`.
- Before changing API routes, auth, DB boundaries, or cross-epic seams, read `_bmad-output/initiative-astraeus-v1/arch-spine-astraeus-v1/arch-spine-astraeus-v1.md`.
- Before pruning or wiring modules, check `AD-1` in `arch-spine-astraeus-v1.md` rather than extending `libs/recommender`, `libs/agent_runtime`, `libs/ensemble`, or placeholder web shells slated for removal in Epic 1.

## Running and verifying

- Use `uv run ...` (add `--offline` in offline/sandboxed shells) for all Python tools on Python `3.14.7` (`.python-version`) and `uv` `0.12.17`; `pytest`, `ruff`, and `mypy` are not on global `PATH`.
- Run `uv run pytest` (or target a package path like `uv run pytest libs/portfolio`) rather than `make test` alone — `make test` (`-m unit`) runs only 238 marked tests and deselects 702 unmarked tests including `libs/portfolio`.
- Start TimescaleDB (`timescale/timescaledb-ha:pg16`) and Redis (`redis:7.2-alpine`) before running `uv run pytest -m integration`.
- Run `uv run ruff check .`, `uv run ruff format --check .`, `uv run mypy apps libs`, `uv run python scripts/import_audit.py`, and `uv run python scripts/env-lint.py` before completing Python changes; keep full `mypy` strictness in `domain`, `config`, `db`, `observability`, `auth`, `entities`, and `universe` even though `pyproject.toml` relaxes 14 other packages.
- Run `cd libs/db && uv run alembic ...` from `libs/db/`, never from the repo root.
- In `apps/web/`: install with `npm ci --legacy-peer-deps` (`.npmrc`); run `./node_modules/.bin/tsc --noEmit --incremental false` for TypeScript checks (CI currently runs no web jobs, and `npm test` / `npm run lint` fail until Epic 1 Story 2 repairs web tooling).

## Conventions that differ from defaults

- Mount business FastAPI routers unprefixed (`/md`, `/features`, `/portfolio`, `/backtests`) instead of `/api/v1/...`; Caddy strips `/api/v1/*` in production.
- In `apps/web/`: send all browser API fetches through `/api/proxy/*`, never directly to FastAPI (`localhost:8000`) or under NextAuth's `/api/auth/*`.
- Use `Environment` enum values `local`, `ci`, `staging`, or `prod` (`libs/config/astraeus_config/base.py`), never `production`.
- Surface raw non-optimal `cvxpy` solver statuses (`infeasible`, `unbounded`, `solver_error`) without substituting fallback weights (`INV-5`).
- Pair `event_ts` and `knowledge_ts` in `UTC TIMESTAMPTZ` for market/feature data and exclude rows with `knowledge_ts > as_of` (`INV-2`).

## Known pitfalls

- Never place `datetime`, `date`, or `Decimal` inside `if TYPE_CHECKING:` in `libs/contracts/` — Pydantic v2 runtime validation and OpenAPI codegen fail without unconditional module-level imports.
- Register `ProxyHeadersMiddleware` last in `apps/api/` (Starlette LIFO order) so `RateLimitMiddleware` reads forwarded client IPs instead of Caddy's IP.
- In `apps/web/`: `lightweight-charts` is `^5.3.0` — call `chart.addSeries(...)`, not removed v4 `addCandlestickSeries` or `addHistogramSeries`.

<!-- /bmad:context -->
