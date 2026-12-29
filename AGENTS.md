## Astraeus

Strictly analysis-only **Quantitative Research, GPU Hybrid RAG/NLP & Multi-Agent Workbench** built as a flagship engineering showcase (`apps/api` FastAPI, `apps/workers` CPU + planned `gpu-worker` on RTX 4050 6 GB, `apps/web` Next.js 16 + Tailwind 4, and `libs/*` on PostgreSQL 16 `timescale/timescaledb-ha:pg16` with TimescaleDB + `pgvector`). Target runtime is **Python `3.13`** (`uv` workspace; `main` still pins `3.14.7` until M0). Architecture, roadmap (`M0`–`M5`), and invariants (`INV-1`..`INV-9`) live in `docs/architecture-overview.md` and `docs/adr/0003-full-suite-quant-rag-langgraph-gpu.md`.

## Policy

- Keep the platform strictly analysis-only (`company/decisions/2026-12-29-resume-flagship-architecture.md`, `INV-1`): never add order submission, broker credentials, OMS, live/paper trading, or opaque buy/sell recommender outputs (`libs/recommender` is slated for deletion in M0).
- **All three showcase pillars are IN SCOPE** (`ADR-0003`):
  1. Classical quant (full suite: `marketdata`, `universe`, `features`, `portfolio`, `strategy`, `regime`).
  2. GPU-accelerated NLP & bitemporal hybrid RAG (`entities`, `altdata`, `nlp`, `rag` running FP16 on RTX 4050 6 GB in `gpu-worker`).
  3. Bounded multi-agent orchestration (**LangGraph** + `PostgresSaver` in `agent_runtime`, zero stub tools, `INV-8` / `INV-9`).
- Do **not** follow superseded `ADR-0002` — do **not** delete `libs/agent_runtime`, `libs/rag`, `libs/nlp`, `libs/altdata`, `libs/entities`, `libs/strategy`, or `libs/regime`.
- Still pruned (`AD-1`, `AD-2`): `libs/recommender`, BERTopic/UMAP/HDBSCAN (`topic_refit`), Redis, MinIO, Celery, Kubernetes, Kafka/Redpanda, CrewAI, and A2A.
- Work on feature branches off `main` and squash merge using Conventional Commits (`feat|fix|chore|refactor|docs|test|ci|infra`, subject under 70 chars; `CONTRIBUTING.md`).
- Write an ADR under `docs/adr/NNNN-*.md` with `**Status**: proposed|accepted|...` (enforced by `.github/workflows/adr-check.yml`) before changing a top-level dependency, naming convention, error/logging schema, or top-level directory.
- Never commit secrets or `.env` / `.env.prod` (add `.env.prod` to `.gitignore` in M0!); add every new `libs/config` `BaseSettings` field to `.env.example` (verified by `scripts/env-lint.py` and `gitleaks`).

## Where things are

- API service (target CPU-only, `<= 800 MB`): `apps/api/astraeus_api/`; batch jobs: `apps/workers/`; Next.js app and BFF proxy: `apps/web/src/`.
- Pure domain types: `libs/domain/`; shared Pydantic DTOs: `libs/contracts/`; settings: `libs/config/`; async DB engine & migrations: `libs/db/`.
- Pillar 1 (Quant): `libs/marketdata/`, `libs/universe/`, `libs/features/`, `libs/portfolio/`, `libs/strategy/`, `libs/regime/`, `libs/ensemble/`.
- Pillar 2 (NLP/RAG): `libs/entities/`, `libs/altdata/`, `libs/nlp/`, `libs/rag/`.
- Pillar 3 (Agents): `libs/agent_runtime/` (target: LangGraph + `PostgresSaver`).
- Before changing API routes, auth, DB boundaries, or cross-pillar seams, read `docs/architecture-overview.md` and `docs/adr/0003-full-suite-quant-rag-langgraph-gpu.md`.

## Running and verifying

- Use `uv run ...` (add `--offline` in offline/sandboxed shells) for all Python tools; `pytest`, `ruff`, and `mypy` are not on global `PATH`. *(Note: `main` currently pins Python `3.14.7` until M0 migrates the workspace to `3.13`.)*
- Run `uv run pytest` (or target a package path like `uv run pytest libs/portfolio`) rather than `make test` alone — `make test` (`-m unit`) runs only 238 marked tests and deselects 702 unmarked tests.
- Start `timescale/timescaledb-ha:pg16` (TimescaleDB + `pgvector`) before running `uv run pytest -m integration`.
- Run `uv run ruff check .`, `uv run ruff format --check .`, `uv run mypy apps libs`, `uv run python scripts/import_audit.py`, and `uv run python scripts/env-lint.py` before completing Python changes; keep full `mypy` strictness in `domain`, `config`, `db`, `observability`, `auth`, `entities`, and `universe`.
- Run `cd libs/db && uv run alembic ...` from `libs/db/`, never from the repo root.
- In `apps/web/`: install with `npm ci --legacy-peer-deps` (`.npmrc`); run `npm test`, `npm run lint`, `./node_modules/.bin/tsc --noEmit --incremental false`, and `npm run build` (CI does not run web jobs yet until M0).

## Conventions that differ from defaults

- Mount business FastAPI routers unprefixed (`/md`, `/features`, `/portfolio`, `/backtests`, `/regime`, `/rag`, `/agents`); Caddy strips `/api/v1/*` in production.
- In `apps/web/`: send all browser API fetches through `/api/proxy/*`, never directly to FastAPI (`localhost:8000`) or under NextAuth's `/api/auth/*`.
- Use `Environment` enum values `local`, `ci`, `staging`, or `prod` (`libs/config/astraeus_config/base.py`), never `production`.
- Surface raw non-optimal `cvxpy` solver statuses (`infeasible`, `unbounded`, `solver_error`) without substituting fallback weights (`INV-5`).
- Pair `event_ts` and `knowledge_ts` in `UTC TIMESTAMPTZ` for market, feature, **and** filing/news rows; exclude `knowledge_ts > as_of` (`INV-2`).
- Keep CUDA `torch` out of `apps/api`; run local NLP models in `gpu-worker` sized for RTX 4050 (6 GB VRAM, `AD-9`).
- Never let an LLM fabricate numeric figures (`INV-8`) or ship stub tools / fake benchmarks (`INV-9`).

## Known pitfalls

- Never place `datetime`, `date`, or `Decimal` inside `if TYPE_CHECKING:` in `libs/contracts/` (`AD-6`).
- Register `ProxyHeadersMiddleware` last in `apps/api/` (Starlette LIFO order) so `RateLimitMiddleware` reads forwarded client IPs (`AD-3`).
- `202605291600_phase5_altdata_nlp.py` silently skips `pgvector` when the Postgres image lacks it — always use `timescale/timescaledb-ha:pg16` (`AD-2`).
- In `apps/web/`: `lightweight-charts` is `^5.3.0` — call `chart.addSeries(...)`, not removed v4 `addCandlestickSeries` or `addHistogramSeries`.
