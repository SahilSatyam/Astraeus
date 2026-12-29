# Deployment Architecture

Status tags are defined in [architecture-overview.md](architecture-overview.md). Target topology follows [ADR-0003](adr/0003-full-suite-quant-rag-langgraph-gpu.md) (`AD-2`, `AD-4`, `AD-5`, `AD-9`, `AD-10`).

## Target Topology

### Core CPU Stack (CI, Laptop, and VPS `READ_ONLY_DEMO`)

| Service | Image / Build | Role |
|---|---|---|
| `postgres` | **`timescale/timescaledb-ha:pg16`** | Single stateful datastore (TimescaleDB + `pgvector` + LangGraph checkpoints) |
| `api` | `apps/api/Dockerfile` (`python:3.13-slim`, CPU-only) | FastAPI HTTP service; `<= 800 MB`; runs `alembic upgrade head` on start in prod `(M5)` |
| `web` | `apps/web/Dockerfile` | Next.js 16 UI + HS256 BFF proxy |
| `workers` | `apps/workers/Dockerfile` | Market data seed / scheduled backfill |
| `caddy` | `caddy:2-alpine` | `prod` only; TLS + routing |

### Optional Local GPU & LLM Profiles (RTX 4050 6 GB Workstation)

| Profile | Service | Role |
|---|---|---|
| `--profile gpu` | `gpu-worker` (Python `3.13` + CUDA PyTorch) | Batch SEC EDGAR/news NLP: FinBERT, `bge-base-en-v1.5`, `bge-reranker-base` (FP16) |
| `--profile local-llm` | `ollama` | Optional local 3B–4B `Q4_K_M` synthesis LLM (`ASTRAEUS_LLM_PROVIDER=ollama`) |
| `--profile obs` | `prometheus`, `grafana`, `jaeger` | Optional observability dashboards & tracing |

There is **no Redis, MinIO, Celery, Kubernetes, or Kafka/Redpanda** in core (`AD-2`).

```mermaid
flowchart TD
    Internet["Reviewer / User"] -->|"443"| Caddy["caddy"]
    Caddy -->|"/api/auth/* and /"| Web["web:3000"]
    Caddy -->|"handle_path /api/v1/*"| API["api:8000 (CPU-only, Py 3.13)"]
    Web -->|"HS256 JWT <= 300 s"| API
    API --> PG[("postgres: timescale/timescaledb-ha:pg16")]
    Workers["workers: market data"] --> PG
    GPUW["gpu-worker (profile: gpu)"] --> PG
    API -.->|"optional profile: local-llm"| Ollama["ollama (3B-4B Q4_K_M)"]
```

### Environments (`Environment` enum)

Valid values: `local`, `ci`, `staging`, `prod` (`production` is **invalid**).

| `ASTRAEUS_ENV` | Purpose | Auth | LLM Provider Default |
|---|---|---|---|
| `local` | Developer workstation + RTX 4050 | Optional (`false` allowed) | `ollama` or cloud key |
| `ci` | GitHub Actions (CPU-only) | Enabled | `replay` (deterministic fixtures) |
| `staging` | Optional pre-prod | Enabled | `replay` or cloud key |
| `prod` | Single VPS (`READ_ONLY_DEMO` showcase) | Enabled; refuses defaults | `replay` (no live LLM spend) |

## Current Drift on `main` (`b759c16`)

| Gap | Where | Target Fix |
|---|---|---|
| Python pinned to `3.14` instead of `3.13` | `.python-version`, `pyproject.toml`, `apps/*/pyproject.toml`, `libs/*/pyproject.toml`, `ci.yml` | **M0** (`AD-10`) |
| Compose uses `timescale/timescaledb:2.15.0-pg16` (no `pgvector`) | `compose.yml`, `compose.prod.yml` | **M0** (`timescale/timescaledb-ha:pg16`) |
| `apps/api` transitively pulls CUDA `torch` | `apps/api/pyproject.toml` | **M0** (`AD-9` CPU/GPU split) |
| Legacy Redis, MinIO, MLflow, JupyterLab still defined | `compose.yml`, `compose.override.yml`, `compose.prod.yml` | **M0** (`AD-2`) |
| Dockerfiles pin `uv:0.6.0`; no root `.dockerignore` | `apps/*/Dockerfile` | **M0** |
| `.env.prod` missing from `.gitignore` | `.gitignore` | **M0** |
| `ci.yml` runs `-m unit` (238/940) and 0 web checks; `deploy.yml` not gated | `.github/workflows/ci.yml`, `deploy.yml` | **M0** (`INV-6`) |
| `compose.prod.yml` sets invalid `ASTRAEUS_ENV: production`, omits migrations | `infra/docker/compose.prod.yml` | **M5** |
| `Caddyfile` captures `/api/auth/*` and omits `handle_path` stripping | `infra/docker/caddy/Caddyfile` | **M5** |
| `scripts/backup-db.sh` creates unencrypted dumps | `scripts/backup-db.sh` | **M5** |
| Pre-pivot compose files (`compose.phase5.yml`, `compose.cloud-agent.yml`) | `infra/docker/` | **M0** (review/consolidate into `gpu` profile) |

## Pruned / Non-Goals

Redis, MinIO, Celery, MLflow, JupyterLab, Kubernetes, Kafka/Redpanda, and multi-host microservice meshes are `[Pruned / Removed]`.
