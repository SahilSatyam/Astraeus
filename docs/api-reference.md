# API Reference

Status tags are defined in [architecture-overview.md](architecture-overview.md). FastAPI OpenAPI (`/docs`, `/openapi.json`) is authoritative when running.

## Conventions

### Pathing (`AD-4`)

FastAPI mounts routers **unprefixed** (`/md`, `/features`, `/portfolio`, `/backtests`, `/regime`, `/rag`, `/agents`, `/healthz`). In production, Caddy exposes `/api/v1/*` and strips that prefix with `handle_path` before forwarding to `api:8000`; `/api/auth/*` goes to `web:3000` (NextAuth). Caddy config updates are `(Planned — M5)`.

Browsers never call FastAPI directly — they call `/api/proxy/*`, which mints short-lived HS256 JWTs (`<= 300 s`).

### Authentication & RBAC (`INV-3`)

- Header: `Authorization: Bearer <JWT>`, HS256, `iss=astraeus`, `aud=astraeus-api`.
- Roles: `VIEWER`, `ANALYST`, `OPERATOR`, `SERVICE`.
- Outside `local`, startup fails if `ASTRAEUS_AUTH_ENABLED=false`.
- Public paths (slash-boundary matched): `/health`, `/healthz`, `/readyz`, `/version`, `/metrics`, `/health/live`, `/health/ready`, `/docs`, `/openapi.json`.

### `READ_ONLY_DEMO` (`INV-7`, `AD-5`)

With `ASTRAEUS_READ_ONLY_DEMO=true`:
- `POST`, `PUT`, `PATCH`, `DELETE` to non-health paths return `403` (`code: astraeus.api.read_only_demo`).
- Anonymous `GET` and `HEAD` resolve as `Role.VIEWER` so evaluators can browse **pre-seeded, persisted artifacts across all three pillars** (data health, portfolio tearsheets, backtests, regime snapshots, RAG traces with citations, and LangGraph agent run transcripts).
- No arbitrary LLM calls or DB writes occur on the public demo.

### Errors & Rate Limiting

- All errors return RFC 7807 `application/problem+json` (`type`, `title`, `status`, `detail`, `code`, `instance`, `trace_id`).
- `RateLimitMiddleware` keys on client IP after `ProxyHeadersMiddleware` (`AD-3`).

## Live Endpoints `[Current / Live]`

### Health & Operations

| Method | Path | Auth | Notes |
|---|---|---|---|
| `GET` | `/healthz` | public | Liveness |
| `GET` | `/readyz` | public | DB connectivity check; `503` when unhealthy |
| `GET` | `/version` | public | Service version metadata |
| `GET` | `/metrics` | public | Prometheus scrape endpoint (excluded from OpenAPI) |

### Market Data (`/md`)

| Method | Path | Auth | Purpose |
|---|---|---|---|
| `POST` | `/md/backfill` | `OPERATOR` / `SERVICE` | Trigger backfill run |
| `GET` | `/md/runs`, `/md/runs/{run_id}` | authenticated | List / inspect backfill runs |
| `GET` | `/md/lineage` | authenticated | Data lineage records (SHA-256 hashes) |
| `GET` | `/md/gaps` | authenticated | Detected missing sessions |
| `GET` | `/md/bars` | authenticated | Query stored bars |
| `GET` | `/md/dlq` | authenticated | Dead-letter entries |
| `POST` | `/md/replay` | `OPERATOR` / `SERVICE` | Replay ingestion |

### Features (`/features`, read-only)

| Method | Path | Auth | Purpose |
|---|---|---|---|
| `GET` | `/features`, `/features/{name}`, `/features/{name}/runs` | authenticated | List / inspect features & materialization runs |

Dynamic SQL DDL/DML routes were deleted (`INV-4`).

### Legacy / Transition Routers on `main`

- `/rag` and `/agents` routes exist on `main` today (`apps/api/astraeus_api/routes/rag.py`, `agents.py`, `altdata.py`, `hitl.py`) with **baseline defects** (stub tools, in-memory run loss, wrong BM25 join). They are being **rebuilt cleanly** in M3–M4 — not deleted.
- `/reco` (`apps/api/astraeus_api/routes/recommender.py`) is **`[Pruned / Removed]`** — delete in M0 (`INV-1`).

## Target Pillar Endpoints `(Planned — M1..M4)`

| Milestone | Method & Path | Purpose |
|---|---|---|
| **M1** | `GET /md/universe` | PIT universe members for `as_of` (`INV-2`) |
| **M1** | `POST /portfolio/holdings`, `GET /portfolio/holdings/{id}` | Import / inspect CSV or JSON holdings |
| **M1** | `POST /portfolio/optimize`, `GET /portfolio/runs/{run_id}` | `MVO`, `Black-Litterman`, `CVaR`, `HRP`, `ERC` + 8 constraints + dual/shadow-price diagnostics; raw solver status (`INV-5`, `AD-7`) |
| **M1** | `POST /portfolio/stress` | `gfc_2008`, `covid_2020`, `rate_shock`, `flash_crash` overlays |
| **M1** | `POST /portfolio/risk` | Historical, parametric, Monte Carlo / t-copula VaR & CVaR |
| **M1** | `POST /portfolio/attribution` | Brinson-Fachler & FF5+MOM (Newey-West HAC) |
| **M1** | `GET /portfolio/tearsheet/{run_id}` | Reproducible HTML/PDF tearsheet |
| **M2** | `POST /backtests/run`, `GET /backtests`, `GET /backtests/{id}` | Cost-honest vectorized/event-driven backtest, walk-forward / purged CV, corrected PSR/DSR |
| **M2** | `POST /regime/fit`, `GET /regime/snapshots` | Chronological HMM regime detection & posteriors |
| **M3** | `POST /rag/search` | Hybrid BM25 + `pgvector` HNSW (`768-d`) + RRF + cross-encoder rerank via `gpu-worker` internal RPC (`bm25_fallback` returned explicitly when offline), PIT `as_of` filtered |
| **M3** | `GET /rag/documents`, `GET /rag/documents/{id}/chunks`, `GET /rag/evals` | Inspect EDGAR corpus, `chunk_id` provenance, and committed Recall@k / MRR benchmarks |
| **M3** | `POST /altdata/ingest` | Enqueue SEC EDGAR / news job into Postgres `gpu_jobs` (`SKIP LOCKED`) for `gpu-worker` |
| **M3** *(internal only)* | `POST /internal/embed`, `POST /internal/rerank`, `GET /healthz` *(on `gpu-worker`, never exposed by Caddy)* | Query-time `BAAI/bge-base-en-v1.5` (`768-d`) embedding & `BAAI/bge-reranker-base` reranking (`ASTRAEUS_GPU_WORKER_URL`) |
| **M4** | `POST /agents/runs` | Launch persisted **LangGraph** research run (`PostgresSaver`, step/cost caps) |
| **M4** | `GET /agents/runs`, `GET /agents/runs/{run_id}` | List / inspect persisted run, checkpoint state, tool calls, citations (`INV-8`) |
| **M4** | `GET /agents/runs/{run_id}/events` | SSE stream of real graph node transitions & token/cost telemetry |
| **M4** | `POST /agents/runs/{run_id}/resume` | Analytical HITL interrupt resume (never trade execution, `INV-1`) |
