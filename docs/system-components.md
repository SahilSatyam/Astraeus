# System Components

Status tags are defined in [architecture-overview.md](architecture-overview.md). Everything below was verified against `main` unless it is tagged `(Planned — E0X)`.

## Applications

### `apps/api` — FastAPI service `[Current / Live]`

- **Purpose:** HTTP interface for market data inspection today, and for portfolio and risk routes in E03.
- **Entrypoint:** `astraeus_api.main:app`; factory `astraeus_api.app.create_app`.
- **Mounted routers that belong to v1:** health (`/healthz`, `/readyz`, `/version`), market data (`/md/*`), features (`/features`, read-only). `/metrics` is exposed by the Prometheus instrumentator.
- **Middleware:** `ProxyHeadersMiddleware` (outermost), `ReadOnlyDemoMiddleware`, `RateLimitMiddleware`, `RequestContextMiddleware`.
- **Errors:** RFC 7807 `application/problem+json` through `AstraeusError` handlers.
- **Planned:** `/portfolio/*` routers `(Planned — E03)`. See [api-reference.md](api-reference.md).

### `apps/web` — Next.js 16 BFF and UI `[Current / Live]`

Active route tree:

| Route | Purpose |
|-------|---------|
| `/` | Home with a link to Data Health |
| `/data-health` | Market data runs, gaps, lineage |
| `/login` | Credentials sign-in (NextAuth 4) |
| `/api/auth/[...nextauth]` | NextAuth handlers |
| `/api/health` | Web health check |
| `/api/proxy/[...path]` | BFF proxy. Forwards `/${path}` to FastAPI with an HS256 JWT (see [ADR-0001](adr/0001-web-tooling-and-jose-jwt.md)). |

Portfolio, import, optimize, stress, and tearsheet pages are `(Planned — E03)`.

### `apps/workers` — batch CLI `[Current / Live, needs rework]`

`astraeus_workers.main` currently runs long-lived tasks: an outbox relay, a streaming task, and a nightly scheduler. The v1 target is a **one-shot zero-key Yahoo Finance seed job** `(Planned — E02)`.

## Libraries

### Core engine: `libs/portfolio` (`astraeus_portfolio`) `[Current / Live as a library]`

The crown jewel. Pure `cvxpy`, NumPy, and SciPy math with no API wiring yet.

| Area | Modules |
|------|---------|
| Optimizers | `mvo` (`MeanVarianceOptimizer`), `black_litterman`, `cvar` (`CVaROptimizer`), `risk_parity` (`RiskParityOptimizer`, ERC). HRP support lives in `risk_parity.py` and `risk/clustering.py`. |
| Constraints (8) | `beta`, `box`, `concentration`, `factor_neutral`, `liquidity`, `sector`, `tracking_error`, `turnover` |
| Covariance | `sample`, `ledoit_wolf`, `factor_model` |
| Risk | `risk/var_cvar.py` (historical, parametric, Monte Carlo VaR/CVaR), `risk/clustering.py`, `risk/validation.py` |
| Stress scenarios (4) | `gfc_2008`, `covid_2020`, `rate_shock`, `flash_crash` |
| Attribution | `brinson` (Brinson-Fachler), `factor_model` (factor regression), `runner` |
| Reporting | `risk_report`, `attribution_report`, `exposure`, `pdf` (`DailyReportRenderer`) |
| Orchestration | `daily_job`, `pit`, `replay`, `tasks` (not wired to the API) |

Caveats to resolve in E03:

- `optimizers/fallback.py` implements a constraint-relaxation `FallbackExecutor` whose default action is `HOLD_PRIOR`. `INV-5` requires surfacing raw solver status without substituting weights. The studio must not route user solves through it.
- Known math defects from the baseline (zeroed asset betas in `run_factor_attribution`, VaR percent-versus-fraction scale) are scheduled for E03.

### Data and platform libraries `[Current / Live]`

| Package | Role |
|---------|------|
| `astraeus_marketdata` | Adapters (`yahoo`, `polygon`, `alpaca`, `alphavantage`, `fred`), ingestion with SHA-256 payload hashing and `data_lineage`, DLQ, gap detection, `adjustments.py`, exchange calendars |
| `astraeus_universe` | Bitemporal security master and universe membership |
| `astraeus_features` | Feature registry, point-in-time retrieval, factor inputs |
| `astraeus_domain` | Identifiers and exceptions |
| `astraeus_contracts` | Shared Pydantic DTOs and `ProblemDetails` |
| `astraeus_config` | `ASTRAEUS_*` settings and the `Environment` enum (`local`, `ci`, `staging`, `prod`) |
| `astraeus_auth` | HS256 JWT validation, `Role` (`VIEWER`, `ANALYST`, `OPERATOR`, `SERVICE`), `public_paths` slash-boundary matching |
| `astraeus_db` | Async SQLAlchemy engines and Alembic migrations (run from `libs/db/`) |
| `astraeus_observability` | `structlog` setup, OpenTelemetry tracing |

## Pruned & Deferred Scope

Do not build on these. They remain on `main` only until their removal lands.

| Module | Tag | Disposition |
|--------|-----|-------------|
| `libs/agent_runtime` | `[Pruned / Removed]` | Delete in E01 Story 3 (`AD-1`) |
| `libs/recommender` | `[Pruned / Removed]` | Delete in E01 Story 3 |
| `libs/ensemble` | `[Pruned / Removed]` | Delete in E01 Story 3 |
| `libs/rag` | `[Pruned / Removed]` | Decouple from core API in E01 Story 3; fate of an optional `ai` extra is `OQ-1` |
| `libs/nlp` | `[Pruned / Removed]` | Same as `libs/rag` |
| `libs/altdata` | `[Pruned / Removed]` | Same as `libs/rag` |
| `libs/entities` | `[Pruned / Removed]` | Same as `libs/rag` |
| `apps/api` routers `agents`, `altdata`, `hitl`, `rag`, `recommender` | `[Pruned / Removed]` | Still mounted in `create_app` today. Delete in E01 Story 3. |
| `apps/workers` `altdata_ingest`, `nlp_worker`, `topic_refit`, `streaming` | `[Pruned / Removed]` | Delete or archive. Streaming is `[Deferred]` (`OQ-2`). |
| `libs/strategy` | `[Deferred]` | Backtest engines and strategies. Frozen post-v1 (E04). |
| `libs/regime` | `[Deferred]` | HMM regime detection. Frozen post-v1 (E04). |

Other pre-pivot infrastructure still present in `infra/docker/` is described in [deployment-architecture.md](deployment-architecture.md).

## Dependency Direction

```mermaid
flowchart TD
    API["apps/api"] -.->|"Planned — E03"| PORT["astraeus_portfolio"]
    API --> MD["astraeus_marketdata"]
    API --> FEAT["astraeus_features"]
    API --> AUTH["astraeus_auth"]
    API --> CON["astraeus_contracts"]
    FEAT --> UNI["astraeus_universe"]
    MD --> DB["astraeus_db"]
    UNI --> DB
    PORT --> DOM["astraeus_domain"]
    WRK["apps/workers"] --> MD
    WEB["apps/web"] -.->|"HTTP via BFF proxy"| API
```

`scripts/import_audit.py` enforces import boundaries in CI.
