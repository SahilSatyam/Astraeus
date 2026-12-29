# Architecture Overview

Astraeus is a strictly analysis-only **Quantitative Research, GPU Hybrid RAG/NLP & Multi-Agent Workbench** built as a flagship engineering showcase ([ADR-0003](adr/0003-full-suite-quant-rag-langgraph-gpu.md)). It combines three deeply integrated, independently testable pillars on top of **PostgreSQL 16 (`timescale/timescaledb-ha:pg16`, with TimescaleDB + `pgvector`)**, **Python `3.13`**, and an **NVIDIA RTX 4050 (6 GB VRAM)** GPU worker profile.

## Status Legend

| Tag | Meaning |
|-----|---------|
| `[Current / Live]` | Verified against `main` (`b759c16`) |
| `(Planned — M0..M5)` | Accepted target architecture in [ADR-0003](adr/0003-full-suite-quant-rag-langgraph-gpu.md); not yet implemented/wired |
| `[Pruned / Removed]` | Out of scope; do not build on or re-introduce |

## Milestone Roadmap

| Milestone | Scope | Status |
|---|---|---|
| **M0 — Foundation & Truthful CI** | Pin Python `3.13`; switch Compose DB to `timescale/timescaledb-ha:pg16`; add `.env.prod` to `.gitignore`; decouple CUDA `torch` from `apps/api`; remove `recommender`, BERTopic, Redis, MinIO, Celery; run full pytest + web checks in CI; gate `deploy.yml` on CI. | Auth/contracts/BFF/SQL-route fixes merged (PRs #123, #124); rest `(Planned — M0)`. |
| **M1 — PIT Data & Core Quant Math** | Fix proportional dividend adjustment + `vwap`, `universe.members()` delisted leak, `features/retrieval.py` table resolution, deduplicate `instruments`/`security_master`; fix `libs/portfolio` zeroed betas, VaR unit scale, disable `FallbackExecutor`; add dual/shadow-price diagnostics; expose `/portfolio/*`. | Libraries exist; fixes & HTTP routes `(Planned — M1)`. |
| **M2 — Full Classical Quant Suite** | Fix & wire `libs/strategy` (`Momentum12_1`, `on_bar()`, NAV cost denominator, PSR/DSR math, walk-forward / purged CV) and `libs/regime` (chronological HMM, `transmat_` inference, sign-aligned labels); decide `libs/ensemble` fate; expose `/backtests` & `/regime`. | Libraries exist with defects; fixes & routes `(Planned — M2)`. |
| **M3 — GPU NLP & Hybrid RAG** | Dedicated `gpu-worker` (CUDA PyTorch, FP16 on RTX 4050 6 GB); real SEC EDGAR 10-K/10-Q/8-K ingest with filing-date `knowledge_ts`; FinBERT sentiment, `bge-base-en-v1.5` embeddings, `bge-reranker-base` reranking, spaCy NER; fix `HybridRetriever._bm25_search` join; committed Recall@k / MRR / faithfulness eval suite. | Library skeletons exist; real ingest/GPU split/evals `(Planned — M3)`. |
| **M4 — LangGraph Multi-Agent Orchestration** | Replace custom loop with **LangGraph** + `PostgresSaver`; zero-stub deterministic quant + RAG tools; step/cost budget caps; `<untrusted_data>` prompt-injection sandboxing; citation verification (`INV-8`); `LLMProvider` (Ollama 3B–4B Q4_K_M / cloud API / deterministic replay fixtures); UI step-trace viewer. | Legacy loop/stubs on `main`; LangGraph rebuild `(Planned — M4)`. |
| **M5 — Showcase Ops & `READ_ONLY_DEMO`** | Fix `compose.prod.yml` (`ASTRAEUS_ENV=prod`, migrations on start) and `Caddyfile` (`handle_path /api/v1/*`, `/api/auth/*` → `web:3000`); encrypted `pg_dump` + restore drill; single-VPS demo pre-seeded with real quant runs, tearsheets, RAG traces, and replayable LangGraph transcripts. | Demo-guard middleware `[Current / Live]`; rest `(Planned — M5)`. |

## Engineering Quality Targets

| Target | Band |
|---|---|
| Core CPU-only `api` image | `<= 800 MB` compressed (`OKR-6`; CUDA `torch` lives only in `gpu-worker`) |
| Quant & PIT fixture parity | Within `1e-6` against reference tests (`OKR-5`) |
| Unauthenticated non-health / dynamic SQL routes | `0` (`INV-3`, `INV-4`) |
| CI coverage | Full retained Python suite + web (`vitest`, `eslint`, `tsc`, `next build`, Playwright smoke) + replay-mode agent/RAG evals (`INV-6`) |
| RTX 4050 peak VRAM | `<= 3.0 GB` NLP batch (`gpu-worker`); `<= 5.2 GB` if co-running quantized 3B–4B local LLM |
| Published README/doc metrics | `100%` backed by committed runnable eval scripts (`INV-9`) |

## Binding Decisions (`AD-1`..`AD-10`)

| ID | Rule |
|---|---|
| `AD-1` | Keep all 3 showcase pillars in scope (full quant suite + NLP/RAG + LangGraph); prune `libs/recommender`, BERTopic/UMAP/HDBSCAN, trading/OMS/brokers, and dead web shells. |
| `AD-2` | Single stateful datastore: `timescale/timescaledb-ha:pg16` (TimescaleDB + `pgvector`). No Redis, MinIO, Celery, Kubernetes, or Kafka/Redpanda in core. Rate limiting is in-memory. |
| `AD-3` | Fail-closed auth outside `local`. `ProxyHeadersMiddleware` registered last (outermost). Zero dynamic SQL routes. |
| `AD-4` | FastAPI routers are unprefixed (`/md`, `/features`, `/portfolio`, `/backtests`, `/regime`, `/rag`, `/agents`). Caddy strips `/api/v1/*` and sends `/api/auth/*` to `web:3000`. BFF mints HS256 JWTs (`<= 300 s`). |
| `AD-5` | `ASTRAEUS_READ_ONLY_DEMO=true` returns `403` on non-health mutations and serves `GET`/`HEAD` as `Role.VIEWER`. Reviewers explore pre-seeded quant, RAG, and LangGraph artifacts anonymously. |
| `AD-6` | `libs/contracts` imports `datetime`, `date`, and `Decimal` unconditionally at module level (never inside `if TYPE_CHECKING:`). |
| `AD-7` | `cvxpy` solves run via `asyncio.to_thread` with a 3 s solver limit and 8 s outer timeout; raw status is persisted and returned. |
| `AD-8` | Multi-agent orchestration uses **LangGraph** with `PostgresSaver` checkpoints (not CrewAI or A2A). |
| `AD-9` | **Slim API / GPU Worker split:** `apps/api` stays CPU-only; CUDA PyTorch models (FinBERT, `BAAI/bge-base-en-v1.5` locked `768-d`, `BAAI/bge-reranker-base`) run in `gpu-worker` (`--profile gpu`) sized for RTX 4050 (6 GB VRAM). Query-time embed/rerank calls `gpu-worker` over internal HTTP (`/internal/embed`, `/internal/rerank`) with explicit `bm25_fallback` when offline; async batch jobs use PostgreSQL `gpu_jobs` (`SKIP LOCKED`). Synthesis LLM runs via `LLMProvider` (Ollama 3B–4B Q4_K_M / cloud API / replay). |
| `AD-10` | Pin the entire Python workspace to **Python `3.13`** (`>=3.13,<3.14`). |

## Invariants (`INV-1`..`INV-9`)

| ID | Invariant |
|---|---|
| `INV-1` | Strictly analysis-only: zero order submission, broker credentials, OMS, live/paper trading, or opaque buy/sell trade recommendations. |
| `INV-2` | Bitemporal PIT correctness: market, feature, **and** filing/news rows pair `event_ts` and `knowledge_ts` (`UTC TIMESTAMPTZ`); queries exclude `knowledge_ts > as_of`. |
| `INV-3` | Fail-closed auth & RBAC: outside `local`, startup refuses `ASTRAEUS_AUTH_ENABLED=false`; non-health routes return `401` without valid credentials. |
| `INV-4` | Zero dynamic SQL DDL/DML HTTP routes. |
| `INV-5` | Explicit solver truth: non-optimal `cvxpy` statuses (`infeasible`, `unbounded`, `solver_error`) are surfaced verbatim with no fallback weights. |
| `INV-6` | Truthful CI: full retained Python suite + web checks + GPU-free replay evals run in CI; `deploy.yml` waits on CI pass. |
| `INV-7` | Honest `READ_ONLY_DEMO`: mutations return `403` (`astraeus.api.read_only_demo`); persisted artifacts for all 3 pillars are browsable via `GET`. |
| `INV-8` | **Zero LLM-fabricated math:** every numeric claim in an agent output references a deterministic tool-call ID; every text claim cites a retrieved `chunk_id` span; missing evidence triggers explicit refusal. |
| `INV-9` | **Zero stub tools or fake benchmarks:** every registered LangGraph tool executes real tested logic; every published metric maps to a committed eval script. |

## System Context

```mermaid
flowchart LR
    User["Reviewer / Operator"] -->|"HTTPS"| Caddy["Caddy (prod)"]
    Caddy -->|"/ and /api/auth/*"| Web["apps/web: Next.js 16 + BFF proxy"]
    Caddy -->|"/api/v1/* (prefix stripped)"| API["apps/api: FastAPI (CPU-only)"]
    Web -->|"HS256 JWT <= 300 s"| API
    API --> PG[("PostgreSQL 16\nTimescaleDB + pgvector")]
    API -->|"LangGraph + PostgresSaver"| LLM["LLMProvider\n(Ollama / Cloud API / Replay)"]
    API -.->|"internal HTTP: /internal/embed, /rerank"| GPU["gpu-worker (profile: gpu)\nRTX 4050 6 GB FP16"]
    GPU -->|"FinBERT, BGE 768-d, SKIP LOCKED jobs"| PG
    YF["Yahoo / Polygon / Alpaca / FRED"] -->|"bars & macro"| Seed["apps/workers"]
    EDGAR["SEC EDGAR 10-K/10-Q/8-K"] -->|"PIT filings"| GPU
    Seed --> PG
```

## Container Topology (Target)

```mermaid
flowchart TD
    subgraph Edge["Edge (prod)"]
        Caddy["caddy:2-alpine"]
    end
    subgraph Core["Core CPU Stack (laptop, CI, VPS demo)"]
        Web["web: Next.js 16, React 19"]
        API["api: FastAPI, Python 3.13, CPU-only"]
        Seed["workers: market data seed & backfills"]
        PG[("postgres: timescale/timescaledb-ha:pg16\n(TimescaleDB + pgvector 768-d + gpu_jobs)")]
    end
    subgraph GPUProfiles["Optional Local GPU Profiles (RTX 4050 6 GB)"]
        GPUW["gpu-worker: CUDA torch, FinBERT, BGE 768-d, reranker"]
        Ollama["ollama: local 3B-4B Q4_K_M synthesis LLM"]
    end
    Caddy --> Web
    Caddy --> API
    Web --> API
    API --> PG
    API -.->|"internal /internal/embed, /rerank"| GPUW
    Seed --> PG
    GPUW --> PG
    API -.->|"optional HTTP"| Ollama
```

Observability (`structlog`, OpenTelemetry, Prometheus `/metrics`) is described in [observability.md](observability.md). UI tokens and state specs live in [design-system.md](design-system.md).

## API Request Lifecycle `[Current / Live]`

Starlette executes middleware LIFO. `create_app` registers `RequestContextMiddleware`, `RateLimitMiddleware`, `ReadOnlyDemoMiddleware`, then `ProxyHeadersMiddleware`:

```mermaid
sequenceDiagram
    participant C as Client
    participant X as Caddy
    participant P as ProxyHeadersMiddleware
    participant R as ReadOnlyDemoMiddleware
    participant L as RateLimitMiddleware
    participant Q as RequestContextMiddleware
    participant H as Router + Auth Dependency
    C->>X: HTTPS request
    X->>P: HTTP + X-Forwarded-For
    P->>R: client IP resolved
    R->>L: "403 if demo mode + mutation"
    L->>Q: "429 if over limit"
    Q->>H: request_id + trace_id bound
    H-->>C: JSON or application/problem+json
```

## Pruned / Non-Goals

| Item | Status | Reason |
|---|---|---|
| Order execution, brokers, OMS, kill-switch, reconciliation loop | `[Pruned / Removed]` | `INV-1` |
| `libs/recommender`, opaque buy/sell picks, trade-approval queues | `[Pruned / Removed]` | `INV-1` (analysis-only) |
| BERTopic / UMAP / HDBSCAN (`topic_refit`) | `[Pruned / Removed]` | High-maintenance sprawl, low showcase signal |
| Redis, MinIO, Celery, Kubernetes, Kafka/Redpanda | `[Pruned / Removed]` | `AD-2`; Postgres handles persistence & checkpoints |
| CrewAI / A2A protocol | `[Pruned / Removed]` | `AD-8`; LangGraph + `PostgresSaver` is cleaner and auditable |
| Multi-tenancy, self-serve signup, Stripe billing | `[Pruned / Removed]` | Engineering showcase, not a SaaS |
