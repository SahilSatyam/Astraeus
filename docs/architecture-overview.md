# Architecture Overview

Astraeus is a **Local-First Interactive `cvxpy` Constraint & Portfolio Stress-Test Studio**. It is strictly analysis-only, deterministic-first, and built for a single operator on a laptop or one VPS, with an optional public `READ_ONLY_DEMO`. The decision is recorded in [ADR-0002](adr/0002-cvxpy-constraint-stress-studio-pivot.md).

## Status Legend

| Tag | Meaning |
|-----|---------|
| `[Current / Live]` | Verified against `main` |
| `[Target v1]` | Planned epic; not yet mounted or deployed. Shown as `(Planned — E0X)` |
| `[Deferred]` | Retained or parked; not part of the v1 launch wedge |
| `[Pruned / Removed]` | Out of scope; listed only in "Pruned / Non-Goals" tables |

## Epic Status

| Epic | Scope | Status |
|------|-------|--------|
| E01 | Security, contracts, pruning, truthful CI | Stories 1 (API auth, contracts, SQL-route removal, demo guard) and 2 (Next.js shell, signed BFF proxy) are merged. Story 3 (dead-module pruning, image diet, CI gate) is not done. |
| E02 | Zero-key PIT market data and universe | `(Planned — E02)`. Adapters and bitemporal schema exist; auto-seeding and adjustment fixes are not done. |
| E03 | Portfolio and `cvxpy` risk studio | `(Planned — E03)`. `libs/portfolio` exists; `apps/api` mounts no `/portfolio/*` routes and `apps/web` has no portfolio pages. |
| E05 | Single-command ops and `READ_ONLY_DEMO` | Demo guard middleware is `[Current / Live]`. Compose, Caddy, backup, and migration-on-start changes are `(Planned — E05)`. |
| E04 | Backtest and HMM regime lab | `[Deferred]` post-v1. |

Build order is E01 → E02 → E03 → E05.

## Goals and Targets

The OKR bands below are proposed targets from the PRD. They are not measured results.

| Target | Band |
|--------|------|
| Clone to seeded Data Health view and portfolio tearsheet | 5 minutes or less, zero paid API keys (`OKR-1`) |
| 50-asset, 5-year CSV import to solved allocation and tearsheet | 5 seconds or less (`OKR-2`) |
| Unauthenticated non-health routes, dynamic SQL routes | 0 (`OKR-3`) |
| CI runs full retained Python and web suites | `OKR-4` |
| Math and PIT parity against reference fixtures | within 1e-6 (`OKR-5`) |
| Core API image | 800 MB or less compressed (`OKR-6`) |
| Host | 2–4 vCPU, 4–8 GB RAM, about $30–$50 per month |

## Architectural Principles

1. **Modular monolith.** One FastAPI service runs deterministic `libs/*` packages in process. `cvxpy` solves run through `asyncio.to_thread` with a bounded budget (`AD-7`).
2. **Point-in-time correctness.** Market and feature data carry `event_ts` and `knowledge_ts` in UTC `TIMESTAMPTZ`. Queries exclude rows with `knowledge_ts > as_of` (`INV-2`).
3. **Explicit solver truth.** A non-optimal `cvxpy` status is returned as-is. The service never fabricates fallback weights (`INV-5`).
4. **Fail closed.** Outside `local`, startup refuses to run with auth disabled, and non-health routes return `401` without credentials (`INV-3`).
5. **No dynamic SQL routes** (`INV-4`) and no trading surface (`INV-1`).
6. **Frozen package names** (`AD-1`). Surviving `astraeus_*` packages are not renamed.

## Binding Decisions

| ID | Rule |
|----|------|
| `AD-1` | Prune dead and AI modules without renaming survivors |
| `AD-2` | Core infrastructure is `postgres`, `api`, `web`, `caddy` (prod), and a one-shot `workers` seed job. Rate limiting is in-memory. |
| `AD-3` | Fail-closed auth. `ProxyHeadersMiddleware` is registered last so it runs outermost. No dynamic SQL routes. |
| `AD-4` | FastAPI routers are unprefixed. Caddy strips `/api/v1/*` and sends `/api/auth/*` to `web:3000`. The BFF proxy mints HS256 JWTs valid for 300 seconds or less. |
| `AD-5` | `ASTRAEUS_READ_ONLY_DEMO=true` returns `403` on non-health mutations and serves `GET`/`HEAD` as `Role.VIEWER`. |
| `AD-6` | `libs/contracts` imports `datetime`, `date`, and `Decimal` unconditionally. |
| `AD-7` | `cvxpy` solves use `asyncio.to_thread` with a 3 s solver limit and 8 s outer timeout. Raw status is persisted. |

Invariants `INV-1`..`INV-7` originated in the retired PRD (`prd-astraeus-v1.md`, removed from the repo); the active ones are summarized above and in [ADR-0002](adr/0002-cvxpy-constraint-stress-studio-pivot.md).

## System Context

```mermaid
flowchart LR
    User["Solo analyst or demo visitor"] -->|"HTTPS"| Caddy["Caddy (prod)"]
    Caddy -->|"/ and /api/auth/*"| Web["apps/web: Next.js 16 and BFF proxy"]
    Caddy -->|"/api/v1/* (prefix stripped)"| API["apps/api: FastAPI"]
    Web -->|"HS256 JWT, 300 s or less"| API
    API --> DB[("PostgreSQL 16 and TimescaleDB 2.15")]
    Workers["apps/workers"] --> DB
    YF["Yahoo Finance (zero-key default)"] -->|"daily bars and actions"| Workers
    Opt["Polygon, Alpaca, FRED (optional user keys)"] -->|"bars and macro series"| Workers
    CSV["Analyst CSV or JSON holdings"] -->|"upload (Planned — E03)"| Web
```

## Container View

```mermaid
flowchart TD
    subgraph Edge["Edge (prod)"]
        Caddy["caddy:2-alpine"]
    end
    subgraph App["Application"]
        Web["web: Next.js 16, React 19"]
        API["api: FastAPI, Python 3.14"]
        Seed["workers: one-shot seed (Planned — E02)"]
    end
    subgraph Data["Data"]
        PG[("postgres: timescale/timescaledb:2.15.0-pg16")]
    end
    Caddy --> Web
    Caddy --> API
    Web --> API
    API --> PG
    Seed --> PG
```

Observability (`structlog`, OpenTelemetry, Prometheus `/metrics`) is described in [observability.md](observability.md).

## API Request Lifecycle

Starlette runs middleware in the reverse of registration order. `create_app` registers `RequestContextMiddleware`, `RateLimitMiddleware`, `ReadOnlyDemoMiddleware`, then `ProxyHeadersMiddleware`, so requests pass through them in this order `[Current / Live]`:

```mermaid
sequenceDiagram
    participant C as Client
    participant X as Caddy
    participant P as ProxyHeadersMiddleware
    participant R as ReadOnlyDemoMiddleware
    participant L as RateLimitMiddleware
    participant Q as RequestContextMiddleware
    participant H as Router and auth dependency
    C->>X: HTTPS request
    X->>P: HTTP with X-Forwarded-For
    P->>R: client IP resolved
    R->>L: "403 if demo mode and mutating method"
    L->>Q: "429 if over limit"
    Q->>H: request_id and trace_id bound
    H-->>C: response, errors as application/problem+json
```

## Data Flows

The three v1 flows are described in [data-flow.md](data-flow.md).

## Pruned / Non-Goals

| Item | Status | Reason |
|------|--------|--------|
| Order execution, brokers, OMS, kill-switch, reconciliation loop | `[Pruned / Removed]` | `INV-1` |
| Multi-agent orchestration, recommender, approval routes, prompt registry | `[Pruned / Removed]` | `AD-1` |
| FinBERT, BERTopic, spaCy, reranking, vector search, CUDA `torch` | `[Pruned / Removed]` | `AD-1`, `OKR-6` |
| Redis, MinIO, Celery, Kubernetes, Kafka | `[Pruned / Removed]` | `AD-2` |
| Real-time WebSocket streaming | `[Deferred]` | `OQ-2` |
| Single-call research briefs (`ai` profile) | `[Deferred]` | `OQ-1` |
| Backtest and HMM regime lab (`libs/strategy`, `libs/regime`) | `[Deferred]` | E04 post-v1 |
| Multi-tenancy, OAuth signup, billing | `[Pruned / Removed]` | Not a hosted SaaS |

Code that still exists on `main` for these items is listed in [system-components.md](system-components.md).
