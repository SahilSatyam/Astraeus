# Deployment Architecture

Status tags are defined in [architecture-overview.md](architecture-overview.md). Target topology follows `AD-2`, `AD-3`, `AD-4`, and `AD-5`. Today's files differ from the target; the gap is listed explicitly.

## Target v1 Topology `(Planned — E05)`

A single host runs Docker Compose with these services:

| Service | Image or build | Role |
|---------|----------------|------|
| `postgres` | `timescale/timescaledb:2.15.0-pg16` | Only stateful service |
| `api` | `apps/api/Dockerfile` | FastAPI. Applies `alembic upgrade head` on start. |
| `web` | `apps/web/Dockerfile` | Next.js 16 and BFF proxy |
| `workers` | `apps/workers/Dockerfile` | **One-shot** zero-key Yahoo Finance seed job, then exits |
| `caddy` | `caddy:2-alpine` | `prod` only. TLS and routing. |

Rate limiting is in process (`InMemoryRateLimiter`). There is no cache, queue, or object store.

```mermaid
flowchart TD
    Internet["Internet"] -->|"443"| Caddy["caddy"]
    Caddy -->|"/api/auth/* and /"| Web["web:3000"]
    Caddy -->|"handle_path /api/v1/* (prefix stripped)"| API["api:8000"]
    Web -->|"API_URL, HS256 JWT"| API
    API --> PG[("postgres:5432")]
    Seed["workers: one-shot seed"] --> PG
```

### Environments

| Env (`ASTRAEUS_ENV`) | Purpose | Auth |
|----------------------|---------|------|
| `local` | Laptop development | May be disabled with `ASTRAEUS_AUTH_ENABLED=false` |
| `ci` | GitHub Actions | Enabled |
| `staging` | Optional pre-production | Enabled |
| `prod` | Single VPS | Enabled; startup refuses default secrets |

The enum is `local`, `ci`, `staging`, `prod`. The value `production` is invalid.

### Production configuration

- Start with `docker compose -f infra/docker/compose.prod.yml --env-file .env.prod up -d`.
- Set `ASTRAEUS_ENV=prod`, `ASTRAEUS_AUTH_ENABLED=true`, a strong `ASTRAEUS_AUTH_JWT_SECRET`, a matching `NEXTAUTH_SECRET`, and `ASTRAEUS_API_FORWARDED_ALLOW_IPS` set to the proxy address.
- Optional: `ASTRAEUS_READ_ONLY_DEMO=true` for a public demo (`INV-7`).
- Caddy routes `/api/auth/*` to `web:3000` and uses `handle_path /api/v1/*` to forward to `api:8000` without the prefix.
- Only Caddy publishes ports (80 and 443).

### Resource envelope

Target host: 2–4 vCPU, 4–8 GB RAM, about $30–$50 per month. See [infrastructure-evaluation.md](infrastructure-evaluation.md).

## Current State on `main` `[Current / Live]`

| File | What it does today |
|------|--------------------|
| `infra/docker/compose.yml` | Infrastructure only: `postgres`, legacy cache and object-store services, `jaeger`, `prometheus`, `grafana` |
| `infra/docker/compose.override.yml` | Adds `api` (runs `alembic upgrade head` then `uvicorn`) and `workers`, with `ASTRAEUS_ENV: local`. It also defines legacy service blocks (see Known Drift). There is no `web` service. Run the UI with `npm run dev` in `apps/web`. |
| `infra/docker/compose.prod.yml` | `api`, `workers`, `web`, `postgres`, legacy cache and object-store services, `caddy` |
| `infra/docker/caddy/Caddyfile` | `/*` to `web:3000`, `/api/*` and `/ws/*` to `api:8000`, with no prefix stripping |
| `make dev` | Builds images, runs `up -d --wait`, runs an init profile, `scripts/verify-stack.sh` (the init step is the legacy object-store bootstrap) |
| Other compose files | `compose.phase5.yml`, `compose.cloud-agent.yml` (pre-pivot; review for removal) |

## Pruned / Non-Goals Still Present: Known Drift

| Gap | Where | Fix |
|-----|-------|-----|
| `ASTRAEUS_ENV: production` is rejected by the `Environment` enum | `compose.prod.yml` (`api` and `workers`) | E05, change to `prod` |
| No migration step | `compose.prod.yml` | E05, run `alembic upgrade head` on start |
| `/api/auth/*` is captured by the `/api/*` rule and goes to the API | `Caddyfile` | E05, route to `web:3000` and use `handle_path` for `/api/v1/*` |
| `workers` is a long-running container with a 4 GB limit | `compose.prod.yml`, `apps/workers` | E02 and E05, one-shot seed job |
| Legacy services still defined: Redis, MinIO, MLflow, JupyterLab, plus `minio-init` and health dependencies on them | `compose.yml`, `compose.prod.yml` | E01 Story 3 and E05 (`AD-2`) |
| `make dev` runs the legacy `minio-init` profile | `Makefile` | E05 |
| Dockerfiles pin `uv:0.6.0`; no root `.dockerignore` | `apps/*/Dockerfile` | E01 Story 3 |
| API image pulls CUDA `torch` through RAG and agent packages | `apps/api/pyproject.toml` | E01 Story 3 (`OKR-6`) |
| `deploy.yml` depends on `build` and `check-secrets`, not on the CI jobs | `.github/workflows/deploy.yml` | E01 Story 3 (`INV-6`) |

## Pruned / Non-Goals

Redis, MinIO, MLflow, JupyterLab, Kubernetes, and separate worker fleets are not part of the v1 topology (`[Pruned / Removed]`). Jaeger, Prometheus, and Grafana are optional observability add-ons, not required services. See [observability.md](observability.md).

