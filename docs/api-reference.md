# API Reference

Status tags are defined in [architecture-overview.md](architecture-overview.md). The **Live Endpoints** section was verified against `apps/api/astraeus_api/app.py` and `apps/api/astraeus_api/routes/` on `main`. The OpenAPI schema at `/docs` and `/openapi.json` is authoritative if it disagrees with this page.

## Conventions

### Pathing (`AD-4`)

FastAPI mounts routers **unprefixed**: `/md`, `/features`, `/healthz`. In production, Caddy exposes the API at `/api/v1/*` and strips that prefix with `handle_path` before forwarding to `api:8000`. `/api/auth/*` goes to `web:3000` (NextAuth). The Caddy change is `(Planned — E05)`. The current `infra/docker/caddy/Caddyfile` does not strip the prefix and does not route `/api/auth/*` to the web app.

Browsers never call FastAPI directly. They call the Next.js BFF at `/api/proxy/*`, which forwards `/${path}` to FastAPI.

### Authentication (`INV-3`)

- Header: `Authorization: Bearer <JWT>`, HS256, `iss=astraeus`, `aud=astraeus-api`.
- The BFF proxy mints tokens valid for 300 seconds or less. Service tokens last 24 hours (`ASTRAEUS_AUTH_SERVICE_TOKEN_EXPIRE_SECONDS`).
- Roles: `VIEWER`, `ANALYST`, `OPERATOR`, `SERVICE`. Mutations require `OPERATOR` or `SERVICE` unless a route says otherwise.
- Outside `local`, startup fails if `ASTRAEUS_AUTH_ENABLED=false`.
- Public paths (matched on a slash boundary): `/health`, `/healthz`, `/readyz`, `/version`, `/metrics`, `/health/live`, `/health/ready`, `/docs`, `/openapi.json`.

### `READ_ONLY_DEMO` (`INV-7`)

With `ASTRAEUS_READ_ONLY_DEMO=true`, `POST`, `PUT`, `PATCH`, and `DELETE` to any non-health path return `403` with `code: astraeus.api.read_only_demo`. Anonymous `GET` and `HEAD` resolve as `Role.VIEWER`.

### Errors

All errors use RFC 7807 `application/problem+json` (`ProblemDetails`): `type`, `title`, `status`, `detail`, `code`, `instance`, `trace_id`.

### Rate limiting

`RateLimitMiddleware` keys on the client IP after `ProxyHeadersMiddleware` resolves it. Limits are configured through `ASTRAEUS_RATE_LIMIT_*` variables. `429` is returned when exceeded.

## Live Endpoints `[Current / Live]`

### Health and operations

| Method | Path | Auth | Notes |
|--------|------|------|-------|
| `GET` | `/healthz` | public | Liveness |
| `GET` | `/readyz` | public | Readiness; checks database connectivity; `503` when unhealthy |
| `GET` | `/version` | public | Service version metadata |
| `GET` | `/metrics` | public | Prometheus scrape endpoint (not in OpenAPI schema) |

### Market data (`/md`)

| Method | Path | Auth | Purpose |
|--------|------|------|---------|
| `POST` | `/md/backfill` | `OPERATOR` or `SERVICE` | Trigger a backfill run |
| `GET` | `/md/runs` | authenticated | List recent runs |
| `GET` | `/md/runs/{run_id}` | authenticated | Run status |
| `GET` | `/md/lineage` | authenticated | Query data lineage |
| `GET` | `/md/gaps` | authenticated | List detected data gaps |
| `GET` | `/md/bars` | authenticated | Query stored bars |
| `GET` | `/md/dlq` | authenticated | List dead-letter entries |
| `POST` | `/md/replay` | `OPERATOR` or `SERVICE` | Replay data from the outbox |

### Features (`/features`, read-only)

| Method | Path | Auth | Purpose |
|--------|------|------|---------|
| `GET` | `/features` | authenticated | List registered features |
| `GET` | `/features/{name}` | authenticated | Feature details |
| `GET` | `/features/{name}/runs` | authenticated | List materialization runs |

The two former dynamic-SQL routes (feature registration and feature backfill) were deleted (`INV-4`). No `/features` route accepts DDL or DML.

## Planned v1 Endpoints `(Planned — E02, E03)`

Not mounted today. Shapes are indicative; the E03 architecture epic fixes them.

| Epic | Method and path | Purpose |
|------|-----------------|---------|
| E02 | `GET /md/universe` or equivalent | Point-in-time universe members for an `as_of` |
| E03 | `POST /portfolio/holdings` | Import CSV or JSON holdings (`PortfolioHoldings`) |
| E03 | `POST /portfolio/optimize` | Run `MVO`, `Black-Litterman`, `CVaR`, `HRP`, or `ERC` with the 8 constraint groups. Returns an `OptimizationRun` with the raw solver status. Solve budget: 3 s solver limit, 8 s outer timeout (`AD-7`). |
| E03 | `POST /portfolio/stress` | Apply `gfc_2008`, `covid_2020`, `rate_shock`, `flash_crash` overlays |
| E03 | `POST /portfolio/risk` | Historical, parametric, and Monte Carlo VaR/CVaR |
| E03 | `POST /portfolio/attribution` | Brinson-Fachler and factor attribution |
| E03 | `GET /portfolio/tearsheet/{run_id}` | Reproducible HTML or PDF export |

On `infeasible`, `unbounded`, or `solver_error`, the response carries the raw status and no weights (`INV-5`).

## Pruned / Non-Goals

These routers are still mounted by `create_app` on `main` and are **scheduled for deletion in E01 Story 3**. Do not integrate with them.

| Prefix | Origin | Status |
|--------|--------|--------|
| `/agents` | Multi-agent runs | `[Pruned / Removed]` (pending deletion) |
| `/altdata` | Alternative-data ingestion | `[Pruned / Removed]` (pending deletion) |
| `/rag` | Retrieval | `[Pruned / Removed]` (pending deletion) |
| `/reco` | Recommender | `[Pruned / Removed]` (pending deletion) |
| human-in-the-loop approval routes | Approval queue | `[Pruned / Removed]` (pending deletion) |

No order submission, broker, or trading routes exist or will be added (`INV-1`).
