# Technology Stack

Versions below come from `pyproject.toml`, `apps/*/pyproject.toml`, `libs/*/pyproject.toml`, `apps/web/package.json`, and `infra/docker/*.yml` on `main`. "Declared" means the constraint in the manifest, not the resolved version in a lockfile. Status tags are defined in [architecture-overview.md](architecture-overview.md).

## Runtime and Tooling

| Item | Declared version | Notes |
|------|------------------|-------|
| Python | `>=3.14,<3.15` (`.python-version` is `3.14.7`) | uv workspace |
| uv | `0.12.17` for local use | The Dockerfiles still pin `ghcr.io/astral-sh/uv:0.6.0`. Upgrade is in E01 Story 3. |
| Node.js | 20 or newer | Web app only |
| Container base | `python:3.14-slim` | `apps/api/Dockerfile` |

## Backend `[Current / Live]`

| Package | Declared | Where | Purpose |
|---------|----------|-------|---------|
| `fastapi` | `>=0.115` | `apps/api` | HTTP framework |
| `uvicorn[standard]` | `>=0.30` | `apps/api` | ASGI server, including `ProxyHeadersMiddleware` |
| `orjson` | `>=3.10` | `apps/api` | JSON responses |
| `httpx` | `>=0.27` | `apps/api`, `libs/marketdata` | HTTP client |
| `prometheus-fastapi-instrumentator` | `>=7.0` | `apps/api` | `/metrics` |
| `opentelemetry-*` (FastAPI, SQLAlchemy, asyncpg, httpx instrumentation) | `>=0.46b0` | `apps/api` | Tracing |
| `sqlalchemy[asyncio]` | `>=2.0` | `libs/db`, `libs/portfolio` | ORM and async engine |
| `alembic` | see `libs/db/pyproject.toml` | `libs/db` | Migrations |
| `pydantic`, `pydantic-settings` | `>=2.7`, `>=2.3` | `libs/contracts`, `libs/config` | DTOs and `ASTRAEUS_*` settings |
| `python-jose[cryptography]` | see `libs/auth/pyproject.toml` | `libs/auth` | HS256 JWT validation |
| `structlog` | `>=24.1` | `libs/observability`, `libs/marketdata`, `libs/features` | JSON logs |
| `opentelemetry-api`, `-sdk`, `-exporter-otlp` | `>=1.25` | `libs/observability` | Tracing SDK |
| `prometheus-client` | `>=0.20` | `libs/observability` | Metrics |
| `numpy` | `>=1.26` | `libs/portfolio` | Numerics |
| `cvxpy` | `>=1.5` | `libs/portfolio` | Convex optimization |
| `scipy` | `>=1.12` | `libs/portfolio` | Numerics |
| `yfinance` | `>=0.2.40` | `libs/marketdata` | Zero-key default data source |
| `exchange-calendars` | `>=4.5` | `libs/marketdata` | Session calendars for gap detection |
| `polars` | `>=1.0` | `libs/features` | Feature computation |

**Solver selection (`OQ-5`, `(Planned — E03)`).** `cvxpy` ships open-source solvers. E03 benchmarks `CLARABEL`, `HIGHS`, and `SCS` on cardinality, turnover, and CVaR fixtures and picks the default. Commercial solvers are not assumed.

## Frontend `[Current / Live]`

| Package | Declared (`apps/web/package.json`) |
|---------|------------------------------------|
| `next` | `16.4.6` |
| `react`, `react-dom` | `19.3.1` |
| `typescript` (dev) | `^5.9.3` (pinned by [ADR-0001](adr/0001-web-tooling-and-jose-jwt.md)) |
| `tailwindcss`, `@tailwindcss/postcss` | `^4` |
| `next-auth` | `^4.24.15` |
| `jose` | `^4.15.9` (direct dependency, ADR-0001; signs BFF JWTs) |
| `@tanstack/react-query` | `^5.108.4` |
| `@tanstack/react-table`, `@tanstack/react-virtual` | `^9.3.1`, `^3.14.31` |
| `zustand` | `^5.1.0` |
| `zod`, `react-hook-form`, `@hookform/resolvers` | `^4.6.7`, `^7.92.0`, `^7.0.10` |
| `echarts`, `echarts-for-react` | `^6.1.0`, `^3.1.0` |
| `lightweight-charts` | `^5.3.0`. Use `chart.addSeries(...)`; the v4 helper methods were removed. |
| `cmdk`, `dompurify` | `^1.1.1`, `^3.5.0` |
| `vitest` | `^5.1.2` (needs `vite` `^7`, ADR-0001) |
| `@playwright/test`, `playwright` | `^1.65.2` |
| `eslint`, `eslint-config-next` | `^10`, `16.4.6` |
| `storybook` and addons | `^11.0.0` (core), `^8.6.14` (addons) |

Browser API calls go through `/api/proxy/*` only. The `generate:api` script writes `src/lib/generated/api-types.ts` from the running API's OpenAPI schema.

## Quality Tooling

| Tool | Declared |
|------|----------|
| `ruff` | `>=0.17.6` |
| `mypy` | `>=2.4.1` (strict in `domain`, `config`, `db`, `observability`, `auth`, `entities`, `universe`; relaxed elsewhere today) |
| `pytest`, `pytest-asyncio`, `pytest-cov` | `>=9.2.0`, `>=1.5.0`, `>=7.1.0` |
| `hypothesis` | `>=6.170.27` |

Run Python tools through `uv run`. Run `uv run pytest` for the full suite; `make test` runs only the `unit`-marked subset.

## Infrastructure

| Component | Version | Status |
|-----------|---------|--------|
| PostgreSQL + TimescaleDB | `timescale/timescaledb:2.15.0-pg16` | `[Current / Live]` |
| Caddy | `caddy:2-alpine` | `[Current / Live]` in `compose.prod.yml`; config fixes `(Planned — E05)` |
| Prometheus, Grafana, Jaeger | `prom/prometheus:v2.53.0`, `grafana/grafana:11.1.0`, `jaegertracing/all-in-one:1.58` | `[Current / Live]` in the dev compose file. Optional for v1. |
| GitHub Actions | `ci.yml`, `deploy.yml`, `docker.yml`, `adr-check.yml`, `infra-lint.yml` | `[Current / Live]`. The `deploy.yml` gating on CI and full test coverage are E01 Story 3. |

**Image budget.** The core `apps/api` image targets 800 MB or less compressed (`OKR-6`). It is not met today because `apps/api` still depends on `astraeus-rag` and `astraeus-agent-runtime`, which pull CUDA `torch` transitively.

## Pruned / Non-Goals

| Technology | Status | Note |
|------------|--------|------|
| PyTorch, Transformers, FinBERT, spaCy, BERTopic, UMAP, HDBSCAN, sentence-transformers | `[Pruned / Removed]` | Declared today only in pruned libraries (`libs/nlp`, `libs/rag`) |
| LLM SDKs | `[Pruned / Removed]` | No LLM in core. An optional `ai` profile is `[Deferred]` (`OQ-1`). |
| Redis, MinIO, Celery | `[Pruned / Removed]` | `libs/marketdata` still declares `redis` and `minio` client packages and `libs/config` still has Redis and MinIO settings. Removal is part of E01 Story 3 (`AD-2`). |
| pgvector | `[Pruned / Removed]` | See [database-guide.md](database-guide.md) |
| Kubernetes, Kafka, Redpanda | `[Pruned / Removed]` | Not used |
| `websockets` streaming client | `[Deferred]` | `libs/marketdata` Alpaca streaming adapter; `OQ-2` |
| `hmmlearn`, `scikit-learn` regime stack | `[Deferred]` | `libs/regime`; E04 |
