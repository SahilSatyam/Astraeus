---
title: "Astraeus v1 — Architecture Spine"
template: arch-spine
label: "Architecture Spine"
version: 1.0.0
category: delivery
status: final
created: "2026-12-05"
updated: "2026-12-05"
sources:
  - _bmad-output/initiative-astraeus-v1/initiative-astraeus-v1.md
  - _bmad-output/initiative-astraeus-v1/prd-astraeus-v1/prd-astraeus-v1.md
  - docs/strategic-evolution-baseline.md
  - pyproject.toml
  - apps/api/pyproject.toml
  - apps/web/package.json
  - infra/docker/compose.yml
  - infra/docker/compose.prod.yml
  - .github/workflows/ci.yml
---

# Astraeus v1 — Architecture Spine

## Table of Contents

- [Context and inherited invariants](#context-and-inherited-invariants) — Initiative baseline, OKR thresholds, invariants, and ratified repo conventions
- [Coupling radar](#coupling-radar) — Cross-epic technical seams swept from PRD epic notes
- [Design paradigm and boundaries](#design-paradigm-and-boundaries) — Modular monolith topology, package pruning, and dependency flow
- [AI and probabilistic boundaries](#ai-and-probabilistic-boundaries) — LLM deferral and advisory HMM regime guardrails
- [Invariants and decisions](#invariants-and-decisions) — Binding architectural decisions (`AD-1`–`AD-7`)
- [Consistency conventions](#consistency-conventions) — Shared naming, config, error, auth, and telemetry rules
- [Stack](#stack) — Verified runtime and tooling versions from live manifests
- [Structural seed and operations](#structural-seed-and-operations) — Deployment topology, operational envelope, scaffold, and core ERD
- [Contract index](#contract-index) — Cross-epic contract pointer table
- [Capability map](#capability-map) — Epic-to-module and decision mapping
- [Explicitly deferred decisions](#explicitly-deferred-decisions) — Choices parked for epic architecture or later phases
- [Open questions](#open-questions) — Remaining spine-level questions with owners

## Context and inherited invariants

This spine governs all five epics under [initiative-astraeus-v1.md](../initiative-astraeus-v1.md) and [prd-astraeus-v1.md](../prd-astraeus-v1/prd-astraeus-v1.md) (`status: final`), with no parent `arch-enterprise`.

- **Inherited numeric OKR gates:** Cold-clone startup to seeded Data Health and Portfolio Tearsheet `<= 10 min` Passable / `<= 5 min` Good (`OKR-1`); 50-asset 5-year `cvxpy` solve and render `<= 15 s` Passable / `<= 5 s` Good (`OKR-2`); `0` SQL DDL/DML routes and `prod` auth enforcement (`OKR-3`); `100%` retained unit tests + Web build Passable / full integration + Playwright Good (`OKR-4`); `0` P0 math/PIT defects Passable / `1e-6` fixture parity Good (`OKR-5`); core API image `<= 1.5 GB` Passable / `<= 800 MB` Good (`OKR-6`).
- **Inherited binary invariants:** Strict analysis-only boundary (`INV-1`), bitemporal `knowledge_ts <= as_of` PIT exclusion (`INV-2`), fail-closed `401` on `prod` non-health routes outside `READ_ONLY_DEMO` GETs (`INV-3`), zero dynamic SQL DDL/DML routes (`INV-4`), explicit `cvxpy` solver status without fabricated weights (`INV-5`), CI deployment gate (`INV-6`), and `403 Forbidden` on `READ_ONLY_DEMO` mutations (`INV-7`).
- **Inherited shared nouns:** `Security`, `AdjustedBar`, `PortfolioHoldings`, `OptimizationRun`, `BacktestRun`, and `RiskTearsheet`.
- **Ratified brownfield conventions (from live code):** Python 3.14 `uv` workspace (`pyproject.toml`), `ASTRAEUS_<DOMAIN>_<KEY>` Pydantic settings with `Environment` (`local|ci|staging|prod`) in `libs/config/astraeus_config/base.py`, RFC 7807 `AstraeusError` problem responses, Alembic async migrations (`libs/db/astraeus_db/migrations/versions`), and Next.js App Router (`apps/web/package.json`).

## Coupling radar

Sweeping `Saved for this epic` notes across `E01`–`E05` surfaces six cross-epic divergence risks:

- **Runtime contract import safety (`E01`–`E05`):** Placing `datetime`, `date`, or `Decimal` inside `if TYPE_CHECKING:` blocks in `libs/contracts` breaks Pydantic v2 models and OpenAPI codegen across downstream epics.
- **Auth, SQL DDL routes, proxy order & Caddy split (`E01`, `E03`, `E04`, `E05`):** Live `features.py` still mounts `POST /features/register` and `/backfill` (`INV-4`), `app.py` adds `ProxyHeadersMiddleware` before `RateLimitMiddleware` (Starlette LIFO runs rate limits before proxy headers), `auth/dependencies.py` uses `startswith` without slash boundaries, and `Caddyfile` routes `/api/*` without preserving `/api/auth/*`.
- **`READ_ONLY_DEMO` across Next.js BFF + FastAPI (`E01`, `E03`, `E05`):** Next.js `/api/proxy/[...path]` rejects unauthenticated requests with `401` before reaching FastAPI unless both BFF and `astraeus_auth` coordinate `READ_ONLY_DEMO` `GET` access and `403` mutation blocks (`INV-7`).
- **Core Compose & image footprint (`E01`, `E02`, `E05`):** `apps/api/pyproject.toml` pulls `astraeus-rag` -> CUDA `torch`, while `base.py` crashes `prod` startup on default `ASTRAEUS_MINIO_SECRET_KEY` even though `AD-2` drops MinIO and Redis.
- **Monorepo package boundaries (`E01`–`E04`):** Consolidating 19 libraries down to 7 via renames during active epic work would break imports across all epics unless frozen once (`AD-1`).
- **Cross-epic PIT & tearsheet seams (`E02` -> `E03`, `E04`):** `E03` and `E04` consume `AdjustedBar` and `Security` (`E02`); `E04` excludes `RiskTearsheet` export so `E03` and `E04` build independently.

## Design paradigm and boundaries

Astraeus v1 uses a **Modular Monolith over a Shared Relational Time-Series Store**. One `FastAPI` service (`apps/api`) executes deterministic Python libraries (`libs/*`) in-process and offloads `cvxpy` solves via `asyncio.to_thread`. One `Next.js` BFF/UI (`apps/web`) proxies browser requests, and one batch CLI/worker (`apps/workers`) seeds zero-key market data into `PostgreSQL 16 + TimescaleDB`.

- **Package boundary trade-off (`AD-1`):** Instead of renaming 12 healthy packages into 7 new names (high import churn across 940 tests for zero user gain), `E01` removes dead/AI dependencies from core and preserves surviving `astraeus_*` package names.
- **Core entity ownership:** `astraeus_universe` owns `Security`; `astraeus_marketdata` owns `AdjustedBar`; `astraeus_portfolio` owns `PortfolioHoldings`, `OptimizationRun`, and `RiskTearsheet`; `astraeus_strategy` owns `BacktestRun`; `astraeus_db` owns SQLAlchemy engines and migrations.
- **Telemetry hooks (`OKR-1`, `OKR-2`):** OpenTelemetry, Prometheus `/metrics`, and `structlog` JSON record startup seed duration (`OKR-1`), `/portfolio/*` solve latency histograms (`OKR-2`), and route auth/4xx/5xx counters (`OKR-3`).

```mermaid
flowchart TD
    Caddy["Caddy Proxy (Prod)"] -->|"/api/auth/*"| Web["apps/web (Next.js 16 + BFF Proxy)"]
    Caddy -->|"/api/v1/* (handle_path)"| API["apps/api (FastAPI + Auth + RateLimit)"]
    Web -->|"HS256 Bearer JWT (/md, /portfolio, /backtests)"| API
    API --> MD["astraeus_marketdata / universe / features"]
    API --> PORT["astraeus_portfolio (cvxpy, asyncio.to_thread)"]
    API --> STRAT["astraeus_strategy / regime"]
    Workers["apps/workers (One-Shot Yahoo Seed / Batch Jobs)"] --> MD
    MD --> DB[("PostgreSQL 16 + TimescaleDB")]
    PORT --> DB
    STRAT --> DB
```

## AI and probabilistic boundaries

- **LLM, RAG & Multi-Agent Deferral:** `E01` excludes all LLM, FinBERT, BERTopic, and RAG modules (`astraeus_rag`, `astraeus_nlp`, `astraeus_altdata`, `astraeus_entities`, `astraeus_agent_runtime`, `astraeus_recommender`) from core `apps/api` and `apps/workers` dependencies, parking AI briefs under `OQ-1` (`Later`). No probabilistic LLM output ever gates auth, `cvxpy` math, or database commits.
- **Advisory HMM Regime Model (`astraeus_regime`, `E04`):** `hmmlearn` regime classification produces strictly advisory analytical labels (`risk_on`, `neutral`, `vol_spike`) fitted chronologically on `AdjustedBar` returns (`INV-2`). `VectorizedEngine` and `astraeus_portfolio` execute deterministically when regime filtering is off, and `E04` verifies `OKR-5` (`1e-6` fixture parity) against a fixed-seed synthetic series.

## Invariants and decisions

### AD-1 — Prune Dead and AI Modules Without Renaming Surviving Packages
- **Binds:** `all`
- **Prevents:** Cross-epic import churn across 940 tests and CUDA `torch` bloat breaching `OKR-6` (`<= 800 MB`).
- **Rule:** `E01` shall delete `libs/recommender`, `libs/agent_runtime`, `libs/ensemble`, dead `apps/api` routers (`agents`, `hitl`, `recommender`, `rag`, `altdata`), and `celery` from `libs/portfolio`. `E01` shall decouple `rag`, `nlp`, `altdata`, and `entities` from core `apps/api` and retain surviving `astraeus_*` import names.
- **Why:** Removes ~60% dead weight and CUDA bloat immediately without breaking 528 passing `libs/portfolio` tests.

### AD-2 — Single-Replica Core Infra and One-Shot Market Seed
- **Binds:** `E01`, `E02`, `E05`
- **Prevents:** Multi-container startup drag breaching `OKR-1` (`<= 5 min`), unauthenticated Redis exposure, and `prod` MinIO secret crashes.
- **Rule:** Default `compose.yml` and `compose.prod.yml` shall run `postgres` (`timescale/timescaledb:2.15.0-pg16`), `api`, `web`, `caddy` (`prod`), and a one-shot `workers` seed job (`E02`). `apps/api` shall use `InMemoryRateLimiter`, and `libs/config` shall remove `MinIOSettings`/`RedisSettings` default-secret blocks from core startup.
- **Why:** Single-VPS solo operation needs neither distributed Redis rate-limit state nor MinIO object storage.

### AD-3 — Fail-Closed Auth, LIFO Proxy Order, and Zero Dynamic SQL Routes
- **Binds:** `E01`, `E02`, `E03`, `E04`, `E05`
- **Prevents:** Caddy IP-bucketing, `/docs` prefix auth bypasses, `INV-4` SQL DDL/DML routes, and `prod` startup enum/secret failures.
- **Rule:** `apps/api` shall delete `POST /features/register` and `POST /features/{name}/backfill` (`INV-4`) and register `ProxyHeadersMiddleware` last (outermost in Starlette LIFO). `libs/auth` shall enforce slash-boundary `public_paths`, `verify_iss`/`verify_aud`, and `enabled=true` outside `local`, while `compose.prod.yml` sets `ASTRAEUS_ENV=prod` and trusted `ASTRAEUS_API_FORWARDED_ALLOW_IPS`.

### AD-4 — Canonical Unprefixed FastAPI Routes, Caddy Stripping, and BFF JWTs
- **Binds:** `E01`, `E03`, `E04`, `E05`
- **Prevents:** Double-prefixed `/api/v1` 404s behind Caddy, CORS drift, and Caddy hijacking NextAuth `/api/auth/*` routes.
- **Rule:** `apps/api` shall mount business routers without `/api/v1` (such as `/md`, `/features`, `/portfolio`, `/backtests`). `Caddy` shall route `/api/auth/*` to `web:3000` and `handle_path /api/v1/*` to `api:8000`, while `apps/web` `/api/proxy/[...path]` forwards `/${path}` with HS256 JWTs (`exp <= 300 s`).

### AD-5 — End-to-End Read-Only Demo Guard (`READ_ONLY_DEMO`)
- **Binds:** `E01`, `E03`, `E05`
- **Prevents:** Public demo `401` lockouts in BFF/auth (`INV-3`) or accidental database writes (`INV-7`).
- **Rule:** When `ASTRAEUS_READ_ONLY_DEMO=true`, `apps/web` `/api/proxy/*` and `apps/api` middleware shall return `403 Forbidden` on non-health mutations. Under `ASTRAEUS_READ_ONLY_DEMO=true`, `apps/web` `/api/proxy/*` shall pass unauthenticated `GET`/`HEAD` requests, and `astraeus_auth.get_current_user` shall issue `Role.VIEWER`.
- **Why:** Keeps `READ_ONLY_DEMO` consistent across Next.js BFF, FastAPI auth, and `INV-7`.

### AD-6 — Unconditional Runtime Imports in `libs/contracts`
- **Binds:** `all`
- **Prevents:** Runtime `PydanticUserError` failures in FastAPI OpenAPI schema generation and `openapi-typescript` codegen.
- **Rule:** Modules under `astraeus_contracts` shall import `datetime`, `date`, and `Decimal` unconditionally at module scope and avoid ORM coupling.

### AD-7 — Bounded `cvxpy` Solve Budget and Raw Solver Status Persistence
- **Binds:** `E03`
- **Prevents:** Blocked async event loops breaching `OKR-2` (`<= 5 s` Good / `<= 15 s` Passable) and silent fallback weights (`INV-5`).
- **Rule:** `apps/api` portfolio routes shall run synchronous `cvxpy` solves via `asyncio.to_thread` with a `3 s` solver `time_limit` and `8 s` outer timeout. `astraeus_portfolio` shall persist and return raw solver status on `OptimizationRun` without fabricated weights (`INV-5`).

## Consistency conventions

| Concern | Convention |
| --- | --- |
| **Error envelope** | All API errors emit RFC 7807 `application/problem+json` via `AstraeusError` handlers (`astraeus_contracts.problem`). |
| **Config & secrets** | `libs/config` loads `ASTRAEUS_<DOMAIN>_<KEY>`; non-local envs fail startup on dev secrets; `scripts/env-lint.py` enforces `.env.example` parity including `AuthSettings` and `MarketDataSettings`. |
| **Environment enum** | Strictly `local`, `ci`, `staging`, or `prod` (`Environment` StrEnum); never `production`. |
| **Timestamps & PIT** | `libs/db` stores all market and feature timestamps in `UTC TIMESTAMPTZ` with paired `event_ts` and `knowledge_ts` (`INV-2`). |
| **Auth & roles** | `libs/auth` validates HS256 JWTs (`iss=astraeus`, `aud=astraeus-api`) across `Role` (`VIEWER|ANALYST|OPERATOR|SERVICE`); `OPERATOR` or `SERVICE` gates all mutations (`INV-3`, `INV-7`). |
| **API & rate-limit paths** | FastAPI mounts routers unprefixed (`/md`, `/features`, `/portfolio`, `/backtests`); `RateLimitMiddleware` keys `/portfolio` and `/backtests`; health stays at `/healthz`, `/readyz`, `/version`. |
| **Frontend types & queries** | `apps/web` generates TypeScript client types via `npm run generate:api` and routes all browser fetches through `/api/proxy/*` (`TanStack Query`). |
| **Observability** | `structlog` JSON logs in `prod`, Prometheus `/metrics`, and OpenTelemetry spans measure startup seed (`OKR-1`) and portfolio solve (`OKR-2`). |

## Stack

*(All versions below verified directly from `pyproject.toml`, `apps/api/pyproject.toml`, `libs/portfolio/pyproject.toml`, `apps/web/package.json`, `infra/docker/compose.yml`, and `.github/workflows/ci.yml`.)*

| Layer | Technology | Pinned / Declared Version | Notes |
| --- | --- | --- | --- |
| **Python Runtime & `uv`** | Python / `uv` | `>=3.14,<3.15` / `0.12.17` | Upgrade Dockerfiles from `uv:0.6.0` (`E01`, avoids py3.14 segfault) |
| **API Framework** | FastAPI + Uvicorn + ORJSON | `>=0.115` / `>=0.30` / `>=3.10` | `apps/api` ASGI service |
| **Database & Time-Series** | TimescaleDB (PostgreSQL 16) + SQLAlchemy + Alembic | `timescale/timescaledb:2.15.0-pg16`, `sqlalchemy[asyncio]>=2.0` | Single DB service (`AD-2`) |
| **Quant & Convex Optimization** | `cvxpy` + `numpy` + `scipy` | `>=1.5` / `>=1.26` / `>=1.12` | Core deterministic math (`celery` removed in `E01`) |
| **Frontend Web Stack** | Next.js + React + TypeScript + Tailwind CSS | `16.4.6` / `19.3.1` / `^7` / `^4` | App Router + `next-auth ^4.24.15` |
| **Charts & Client State** | `lightweight-charts` + `echarts` + `TanStack Query` + `zustand` | `^5.3.0` / `^6.1.0` / `^5.108.4` / `^5.1.0` | Upgrade `PriceChart` to v5 APIs (`E01`) |
| **Reverse Proxy** | Caddy | `caddy:2-alpine` | Automatic TLS + `/api/auth` vs `/api/v1` split (`AD-4`) |
| **Quality & Testing** | `ruff`, `mypy`, `pytest`, `hypothesis`, `vitest`, `@playwright/test` | `>=0.17.6` / `>=2.4.1` / `>=9.2.0` / `>=6.170.27` / `^5.1.2` / `^1.65.2` | Full Python + Web CI gate (`INV-6`) |

## Structural seed and operations

- **Environments:** `local` (`make dev` / `compose.yml`, `ASTRAEUS_AUTH_ENABLED=false` allowed), `ci` (ephemeral Postgres service, strict lint + retained tests), and `prod` (`compose.prod.yml` + `Caddyfile` + `--env-file .env.prod` + strong JWT/DB secrets + optional `ASTRAEUS_READ_ONLY_DEMO=true`).
- **Operational & Cost Envelope:** Target single-VPS footprint (`2–4 vCPU`, `4–8 GB RAM`, `~$30–$50/mo`); zero mandatory paid market-data or LLM keys (`yfinance` default); automatic `alembic upgrade head` on startup; encrypted `pg_dump` backups (`backup-db.sh`) verified via `pg_restore` (`E05`).
- **Verification Gates (`E01`, `INV-6`):** GitHub Actions CI blocks deploy on `ruff`, staged `mypy` strictness across retained core packages (`E01`–`E04`), full retained `pytest` unit + integration suite, `vitest`, `tsc`, `eslint`, `next build`, updated `scripts/import_audit.py` scanning all retained `apps/` and `libs/` for `INV-1`, updated `scripts/env-lint.py`, root `.dockerignore`, and `apps/api` image size `<= 800 MB` (`OKR-6`).
- **Minimal Directory Scaffold:** `apps/api` (FastAPI), `apps/web` (Next.js 16), `apps/workers` (seed/batch jobs), `libs/{config,auth,domain,contracts,db,observability,marketdata,universe,features,portfolio,strategy,regime}`, optional `--extra ai` (`libs/{altdata,nlp,rag,entities}`), `infra/docker/{caddy,postgres,compose.yml,compose.prod.yml}`.

```mermaid
erDiagram
    Security ||--o{ AdjustedBar : "prices"
    PortfolioHoldings }o--|{ Security : "holds"
    PortfolioHoldings ||--o{ OptimizationRun : "optimizes"
    OptimizationRun ||--o| RiskTearsheet : "produces"
    BacktestRun }o--|{ Security : "simulates"
```

## Contract index

| Contract | Status | Owning Epic | Canonical Path |
| --- | --- | --- | --- |
| **Shared API & Health Contracts** | Existing (Broken `TYPE_CHECKING`, fix in `E01`) | `E01` | `libs/contracts/astraeus_contracts/` |
| **Auth Principal & HS256 JWT** | Existing (`public_paths` / `verify_*` fix in `E01`) | `E01` | `libs/auth/astraeus_auth/` |
| **Market Data & PIT Feature Contracts** | Planned (`arch-epic` for `E02`) | `E02` | `_bmad-output/initiative-astraeus-v1/tickets/epic-pit-marketdata-universe/` |
| **Portfolio CSV, Optimize & Tearsheet API** | Planned (`arch-epic` for `E03`) | `E03` | `_bmad-output/initiative-astraeus-v1/tickets/epic-portfolio-cvxpy-risk-studio/` |
| **Backtest & Regime Lab API** | Planned (`arch-epic` for `E04`) | `E04` | `_bmad-output/initiative-astraeus-v1/tickets/epic-backtest-regime-lab/` |

## Capability map

| Epic | Capability | Code Location | Governing Decisions & Conventions |
| --- | --- | --- | --- |
| **E01** | Security, Contracts, Pruning & CI | `apps/api`, `apps/web`, `libs/auth`, `libs/contracts`, `.github/workflows` | `AD-1`, `AD-2`, `AD-3`, `AD-4`, `AD-5`, `AD-6`, Error/Auth/Config conventions |
| **E02** | Zero-Key PIT Market Data & Universe | `libs/marketdata`, `libs/universe`, `libs/features`, `apps/workers` | `AD-2`, `AD-3` (`INV-4`), `AD-6`, PIT Timestamp convention (`INV-2`) |
| **E03** | Portfolio & `cvxpy` Risk Studio | `libs/portfolio`, `apps/api/astraeus_api/routes/portfolio.py`, `apps/web` | `AD-4`, `AD-5`, `AD-6`, `AD-7`, Frontend Types/Observability conventions |
| **E04** | Strategy Backtest & Regime Lab | `libs/strategy`, `libs/regime`, `apps/api/astraeus_api/routes/`, `apps/web` | `AD-4`, `AD-6`, AI/Probabilistic boundaries, PIT convention |
| **E05** | Single-Command Ops & Read-Only Demo | `infra/docker/`, `scripts/backup-db.sh`, `docs/runbooks.md` | `AD-2`, `AD-3`, `AD-4`, `AD-5` |

## Explicitly deferred decisions

| Deferred Decision | Owning Epic | Revisit Trigger |
| --- | --- | --- |
| Concrete `mypy` strictness rollout sequence across `astraeus_portfolio` and `astraeus_strategy` | `E01` (`arch-epic`) | During `E01` CI hardening |
| Exact `apps/web` route tree (`/data-health`, `/portfolio`, `/backtests`) and BFF error mapping | `E01` / `E03` (`ux-system` + `arch-epic`) | Before `E01` web shell repair |
| `Instrument` (`libs/marketdata`) vs. `SecurityMaster` (`libs/universe`) table deduplication | `E02` (`arch-epic`) | At `E02` inception |
| `PortfolioHoldings` & `OptimizationRun` database tables, CSV schema, and `cvxpy` default solver (`CLARABEL` vs `SCS`/`HIGHS`, `OQ-5`) | `E03` (`arch-epic`) | At `E03` inception |
| Exact `BacktestRun` JSON payload and `hmmlearn` hyperparameter bounds | `E04` (`arch-epic`) | At `E04` inception |
| `READ_ONLY_DEMO` static snapshot vs. live Postgres container on VPS (`OQ-4`) | `E05` (`arch-epic`) | Before `E05` inception |
| Optional AI/EDGAR `--profile ai` (`rag`, `nlp`, `altdata`, `entities`) and `StreamingWorker` daemon | Post-`E05` (`OQ-1`, `OQ-2`) | After `E05` passes `OKR` Good bands |

## Open questions

- **OQ-4 (Demo Hosting Topology):** Confirm with Founder before `E05` whether `READ_ONLY_DEMO` runs on a single ~$30/mo VPS (`PostgreSQL + TimescaleDB` read-only snapshot) or a pre-rendered static export.
- **OQ-5 (`cvxpy` Default OSS Solver):** Benchmark `CLARABEL`, `HIGHS`, and `SCS` across cardinality/CVaR fixtures (`E03` inception, owned by Amelia).
- **Optional `ai` Package Fate (`OQ-1`):** Confirm after `E05` whether `libs/rag`, `libs/nlp`, `libs/altdata`, and `libs/entities` remain as an optional `--extra ai` or are permanently deleted.
