# Troubleshooting Guide

Status tags are defined in [architecture-overview.md](architecture-overview.md). Sections for E03 features are `(Planned — E03)`.

## Decision Tree

```mermaid
flowchart TD
    A["Problem"] --> B{"Where?"}
    B -->|"Startup"| C["Stack or service will not start"]
    B -->|"401 or 403"| D["Auth and demo mode"]
    B -->|"Routing"| E["Proxy and Caddy"]
    B -->|"Missing or stale data"| F["Market data"]
    B -->|"Optimization"| G["cvxpy solve (Planned E03)"]
    B -->|"Build"| H["uv, Python 3.14, Docker"]
    C --> C1["See Startup"]
    D --> D1["See Auth"]
    E --> E1["See Routing"]
    F --> F1["See Market data"]
    G --> G1["See Solver"]
    H --> H1["See Build"]
```

## Startup

| Symptom | Cause | Fix |
|---------|-------|-----|
| API exits with "Refusing to start in env=... with auth disabled" | `ASTRAEUS_ENV` is not `local` and `ASTRAEUS_AUTH_ENABLED=false` | Set `ASTRAEUS_AUTH_ENABLED=true`, or use `ASTRAEUS_ENV=local` for development |
| Validation error on `ASTRAEUS_ENV` | The enum is `local`, `ci`, `staging`, `prod`. `production` is invalid. `compose.prod.yml` on `main` still uses `production` until E05. | Use `prod` |
| API exits complaining about a default secret | Non-local env with a default `ASTRAEUS_DB_PASSWORD` or JWT secret | Set strong values in the env file |
| `/readyz` returns `503` | Database unreachable | Check `docker compose ps`, the `ASTRAEUS_DB_*` values, and that migrations ran |
| `relation ... does not exist` | Migrations not applied | `cd libs/db && uv run alembic upgrade head` |
| Migration fails on `CREATE EXTENSION vector` | Migration `202605291600` still requires an extension the TimescaleDB image does not ship | Known defect, fix in E01 Story 3 (see [database-guide.md](database-guide.md)) |
| Port 5432 or 8000 already in use | Another local service | Stop it or change the published port |

## Auth

| Symptom | Cause | Fix |
|---------|-------|-----|
| `401` on every non-health route in prod | Expected without a token (`INV-3`) | Call through the web app, or send a valid Bearer token |
| `401` even when signed in | JWT secret differs between `web` and `api`, or `iss` and `aud` differ | Align `ASTRAEUS_AUTH_JWT_SECRET`. Issuer is `astraeus`, audience is `astraeus-api`. |
| `401` after a few minutes | BFF tokens last 300 seconds or less | Reload; the proxy mints a new token per request |
| `403` on `POST` with `code: astraeus.api.read_only_demo` | `ASTRAEUS_READ_ONLY_DEMO=true` (`INV-7`) | Expected in demo mode. Unset the variable and restart to write. |
| `403` with a role message | Route needs `OPERATOR` or `SERVICE` (for example `POST /md/backfill`) | Use a token with that role |
| `429` for all users at once | The rate limiter sees one IP, usually the proxy | Set `ASTRAEUS_API_FORWARDED_ALLOW_IPS` to the proxy address. Confirm `ProxyHeadersMiddleware` is outermost (`AD-3`). |
| Public docs paths blocked or too open | `public_paths` match on a slash boundary | Check `AuthSettings.public_paths` |

## Routing

| Symptom | Cause | Fix |
|---------|-------|-----|
| `404` from the API for `/api/v1/...` | FastAPI routes are unprefixed; Caddy must strip `/api/v1/*` with `handle_path` (`AD-4`) | The current `Caddyfile` does not. Fixed in E05. |
| NextAuth sign-in loops or returns API errors | `/api/auth/*` is routed to the API instead of `web:3000` | The current `Caddyfile` routes all `/api/*` to the API. Fixed in E05. |
| Browser calls `localhost:8000` and fails with CORS | Frontend bypasses the proxy | All browser calls must use `/api/proxy/*` |
| Chart errors such as `addCandlestickSeries is not a function` | `lightweight-charts` v5 removed it | Use `chart.addSeries(...)` |

## Market Data

| Symptom | Cause | Fix |
|---------|-------|-----|
| Empty bars or an incomplete range | Yahoo Finance rate limit, ticker change, or upstream outage | Retry with fewer symbols or later. Check `GET /md/runs` and `/md/dlq`. |
| Data Health shows gaps | Missing sessions per the exchange calendar | Re-run the backfill for the range, then re-check `/md/gaps` |
| Prices look wrong around splits or dividends | `adjustments.py` uses arithmetic dividend subtraction and leaves `vwap` unadjusted until E02 | Known defect `(Planned — E02)` |
| Features return nothing | Retrieval resolves feature table names incorrectly until E02 | Known defect `(Planned — E02)` |
| `/data-health` page error | Response shape drifted from the page's types | Check the API response and regenerate types with `npm run generate:api` |
| Rows missing for an `as_of` | `knowledge_ts` after `as_of` is excluded by design (`INV-2`) | Query a later `as_of` |

## Solver `(Planned — E03)`

| Status | Meaning | Fix |
|--------|---------|-----|
| `infeasible` | Constraints conflict | Relax `turnover`, `box`, `tracking_error`, `concentration`, `sector`, `beta`, `liquidity`, or `factor_neutral` one at a time. No fallback weights are returned (`INV-5`). |
| `unbounded` | No bound on the objective | Add a budget or `box` constraint |
| `solver_error` | Numerical failure or the 3 s solver limit | Try another open-source solver (`CLARABEL`, `HIGHS`, `SCS`), scale inputs, or reduce constraints. The outer timeout is 8 s (`AD-7`). |
| Covariance not positive semidefinite | Short history or collinear assets | Use the `ledoit_wolf` covariance estimator |
| Very large VaR or CVaR values | Percent-versus-fraction scale mismatch | Known defect fixed in E03; verify against the fixtures |

## Build

| Symptom | Cause | Fix |
|---------|-------|-----|
| `pytest`, `ruff`, or `mypy` not found | Not on the global path | Prefix with `uv run` |
| Wrong Python | Not 3.14.7 | `uv python install 3.14.7`; `uv sync` |
| Docker build segfaults or fails on the Python 3.14 image | The Dockerfiles pin `uv:0.6.0` | Upgrade to `0.12.17` (E01 Story 3) |
| API image is several GB | `apps/api` still depends on RAG and agent packages, which pull CUDA `torch` | E01 Story 3 (`OKR-6`) |
| `npm ci` peer-dependency errors | Peer conflicts | `npm ci --legacy-peer-deps` (see `.npmrc`) |
| `npm test` fails with a missing `vite` | Old checkout before ADR-0001 | Pull `main`; `vite` `^7` is now a dev dependency |
| `npm run lint` crashes on a TypeScript version error | TypeScript 7 | ADR-0001 pins `^5.9.3` |
| `make test` passes but CI fails or vice versa | `make test` runs only unit-marked tests | Run `uv run pytest` |

## Pruned / Non-Goals

Troubleshooting for the cache service, object store, GPU or CUDA setups, NLP models, vector search, and message streams is `[Pruned / Removed]`. If you hit one of those on `main`, the module involved is scheduled for deletion; see [system-components.md](system-components.md).
