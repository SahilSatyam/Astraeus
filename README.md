# Astraeus

[![Python 3.13 Target](https://img.shields.io/badge/Python-3.13%20target-3776AB?logo=python&logoColor=white)](pyproject.toml)
[![FastAPI 0.115+](https://img.shields.io/badge/FastAPI-0.115%2B-009688?logo=fastapi&logoColor=white)](apps/api/pyproject.toml)
[![Next.js 16 + Tailwind 4](https://img.shields.io/badge/Next.js-16%20%2B%20Tailwind%204-000000?logo=nextdotjs&logoColor=white)](apps/web/package.json)
[![PostgreSQL 16 TimescaleDB + pgvector](https://img.shields.io/badge/PostgreSQL%2016-TimescaleDB%20%2B%20pgvector-4169E1?logo=postgresql&logoColor=white)](docs/database-guide.md)
[![cvxpy](https://img.shields.io/badge/Optimization-cvxpy-1F4E79)](libs/portfolio/pyproject.toml)
[![LangGraph](https://img.shields.io/badge/Orchestration-LangGraph-1C3C3C)](docs/adr/0003-full-suite-quant-rag-langgraph-gpu.md)
[![PyTorch FP16 RTX 4050 6 GB](https://img.shields.io/badge/PyTorch-FP16%20%C2%B7%20RTX%204050%206%20GB-EE4C2C?logo=pytorch&logoColor=white)](docs/adr/0003-full-suite-quant-rag-langgraph-gpu.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Strictly analysis-only **Quantitative Research, GPU Hybrid RAG/NLP & Multi-Agent Workbench** built as a flagship engineering showcase ([ADR-0003](docs/adr/0003-full-suite-quant-rag-langgraph-gpu.md)).

> **Strictly Analysis-Only (`INV-1`):** Astraeus performs **zero** order submission, stores **zero** broker credentials, includes **zero** OMS or live/paper trading execution, and produces **zero** opaque buy/sell trade recommendations. Policy isolation is enforced continuously in CI via [`scripts/import_audit.py`](scripts/import_audit.py).

---

## Architecture & Capabilities

Astraeus unifies three deeply integrated, independently testable pillars on a modular monorepo backed by PostgreSQL 16 (`timescale/timescaledb-ha:pg16` with TimescaleDB and `pgvector`):

### 1. Classical Quantitative Finance (Full Suite)

**Packages:** [`libs/marketdata/`](libs/marketdata/) · [`libs/universe/`](libs/universe/) · [`libs/features/`](libs/features/) · [`libs/portfolio/`](libs/portfolio/) · [`libs/strategy/`](libs/strategy/) · [`libs/regime/`](libs/regime/) · [`libs/ensemble/`](libs/ensemble/)

- **Point-in-Time (PIT) Market Data (`libs/marketdata`):** Multi-source ingestion adapters (`yahoo`, `polygon`, `alpaca`, `alphavantage`, `fred`), `exchange_calendars` session gap detection, SHA-256 `data_lineage`, dead-letter queue (DLQ) handling, and `market_bars_raw` / `market_bars_adjusted` / `corporate_actions` storage pairing `event_ts` and `knowledge_ts` in `UTC TIMESTAMPTZ` (`INV-2`).
- **Bitemporal Universe & Features (`libs/universe`, `libs/features`):** Point-in-time security master and universe membership resolution alongside a Polars-backed feature DSL, backfill, and retrieval registry.
- **Convex Portfolio Optimization (`libs/portfolio`):** `MVO`, `Black-Litterman`, `CVaR`, and `Risk Parity` (`ERC`, `HRP`) solvers across 8 composable constraint modules (`beta`, `box`, `concentration`, `factor_neutral`, `liquidity`, `sector`, `tracking_error`, `turnover`), Ledoit-Wolf / sample / factor covariance estimators, and explicit raw `cvxpy` solver status reporting (`optimal`, `infeasible`, `unbounded`, `solver_error`) with zero fallback weight substitution (`INV-5`; `ADR-0003` target API execution via `asyncio.to_thread` with a `3 s` solver limit and `8 s` outer timeout).
- **Risk, Stress & Attribution (`libs/portfolio`):** Empirical (non-parametric), parametric, and Monte Carlo / t-copula VaR & CVaR; 4 crisis stress overlays (`gfc_2008`, `covid_2020`, `rate_shock`, `flash_crash`); Brinson-Fachler and factor-model attribution; and reproducible PDF, exposure, risk, and attribution reporting.
- **Backtesting, Regimes & Ensembles (`libs/strategy`, `libs/regime`, `libs/ensemble`):** Vectorized and event-driven backtest engines, transaction-cost modeling, walk-forward and Monte Carlo evaluation, PSR/DSR statistics, chronological HMM/GMM regime detection, and signal-combination / correlation-penalty ensemble utilities.

### 2. GPU-Accelerated NLP & Bitemporal Hybrid RAG

**Packages:** [`libs/entities/`](libs/entities/) · [`libs/altdata/`](libs/altdata/) · [`libs/nlp/`](libs/nlp/) · [`libs/rag/`](libs/rag/)

Architected around an isolated **`gpu-worker`** service (`--profile gpu`) sized for an **NVIDIA RTX 4050 (6 GB VRAM)** running **FP16** sequential batch inference (`ADR-0003`), backed by **`timescale/timescaledb-ha:pg16`** (TimescaleDB + `pgvector`):

- **PIT Filings & Entity Resolution (`libs/altdata`, `libs/entities`):** SEC EDGAR (`10-K`, `10-Q`, `8-K`) and RSS/alt-data ingestion preserving true filing acceptance timestamps (`knowledge_ts`, never overwritten with `now()`, `INV-2`), paired with entity master and ticker/CIK alias resolution.
- **NLP Pipeline (`libs/nlp`):** HTML/text cleaning, token-aware chunking, CPU spaCy NER (`en_core_web_sm`) and entity linking, FP16 financial sentiment scoring (`ProsusAI/finbert`), and canonical **`768-d`** dense embeddings (`BAAI/bge-base-en-v1.5`, FP16 on `gpu-worker`; single `vector(768)` HNSW schema).
- **Bitemporal Hybrid Retrieval (`libs/rag`):** PIT-filtered (`knowledge_ts <= as_of`) **BM25** (PostgreSQL `GIN` full-text search) + **dense cosine similarity** (`pgvector` `vector(768)` HNSW) fused via **Reciprocal Rank Fusion (RRF, `k=60`)** and cross-encoder reranking (`BAAI/bge-reranker-base`, FP16). `apps/api` calls `gpu-worker` over internal HTTP (`/internal/embed`, `/internal/rerank`) and degrades explicitly to `bm25_fallback` when offline; batch jobs run via PostgreSQL `gpu_jobs` (`SELECT ... FOR UPDATE SKIP LOCKED`).

### 3. Bounded Multi-Agent Orchestration (`LangGraph`)

**Package & Services:** [`libs/agent_runtime/`](libs/agent_runtime/) · [`apps/api/`](apps/api/) · [`apps/web/`](apps/web/)

- **Stateful Checkpointed Graphs (`LangGraph` + `PostgresSaver`):** `agent_runtime` is architected on **`LangGraph`** with PostgreSQL checkpointing (**`PostgresSaver`**), coordinating deterministic Pillar 1 quantitative tools and Pillar 2 hybrid RAG retrieval with zero stub tools (`INV-9`).
- **Slim CPU-Only API & Signed BFF (`apps/api`, `apps/web`):** Target `apps/api` runs as a slim CPU-only FastAPI service (Python `3.13` target, `<= 800 MB` image budget) mounting unprefixed business routers (`/md`, `/features`, `/portfolio`, `/backtests`, `/regime`, `/rag`, `/agents`, with `/portfolio`, `/backtests`, and `/regime` comprising the target Pillar 1 HTTP surface). The Next.js `16` + Tailwind `4` workbench communicates exclusively through a signed HS256 BFF proxy (`/api/proxy/*`, `<= 300 s` token TTL).
- **Pluggable `LLMProvider` (`ASTRAEUS_LLM_PROVIDER`):** Supports local quantized 3B–4B `Q4_K_M` synthesis via **Ollama** (`--profile local-llm`), optional cloud APIs (Anthropic / OpenAI / Gemini), and a deterministic **`replay`** fixture provider for GPU-free CI and public `READ_ONLY_DEMO` (`INV-7`).
- **Multi-Layer Guardrails ([`libs/agent_runtime/astraeus_agent_runtime/guardrails.py`](libs/agent_runtime/astraeus_agent_runtime/guardrails.py)):** `<untrusted_data>` XML prompt-injection sandboxing on retrieved text, step and token/USD cost caps, citation and numeric verification (`INV-8`: every numeric figure cites a persisted tool-call ID; every text claim cites a `chunk_id`), explicit refusal on missing evidence or infeasible solves, and replayable step-trace UI inspection.

---

## System Architecture

```mermaid
flowchart LR
    User["Reviewer / Operator"] -->|"HTTPS"| Caddy["Caddy (prod TLS)"]
    Caddy -->|"/ and /api/auth/*"| Web["apps/web: Next.js 16 + BFF (/api/proxy/*)"]
    Caddy -->|"/api/v1/* (prefix stripped)"| API["apps/api: FastAPI (CPU-only, Python 3.13 target)"]
    Web -->|"HS256 JWT <= 300 s"| API
    API -->|"LangGraph + PostgresSaver"| LLM["LLMProvider\n(Ollama 3B-4B Q4_K_M / Cloud API / Replay)"]
    API --> PG[("PostgreSQL 16\ntimescale/timescaledb-ha:pg16\nTimescaleDB + pgvector 768-d + gpu_jobs + PostgresSaver")]
    Workers["apps/workers (CPU)\nMarket data & backfills"] --> PG
    API -.->|"internal /internal/embed, /rerank"| GPU["gpu-worker (--profile gpu)\nRTX 4050 6 GB FP16:\nProsusAI/finbert, BAAI/bge-base-en-v1.5, BAAI/bge-reranker-base"]
    GPU -->|"SKIP LOCKED jobs & vectors"| PG
```

- **Single stateful datastore (`timescale/timescaledb-ha:pg16`):** Target core architecture uses PostgreSQL 16 (`TimescaleDB` + `pgvector` + `PostgresSaver` checkpoints) with no Redis, MinIO, Celery, Kubernetes, Kafka/Redpanda, CrewAI, or A2A.

---

## Engineering Invariants (`INV-1`..`INV-9`)

| ID | Invariant |
|---|---|
| `INV-1` | **Strictly analysis-only:** Zero order submission, broker credentials, OMS, live/paper trading, or opaque buy/sell recommender outputs. |
| `INV-2` | **Bitemporal PIT correctness:** Market, feature, and filing/news rows pair `event_ts` and `knowledge_ts` (`UTC TIMESTAMPTZ`); queries exclude `knowledge_ts > as_of`. |
| `INV-3` | **Fail-closed auth & RBAC:** Outside `local`, startup refuses `ASTRAEUS_AUTH_ENABLED=false`; non-health routes return `401` without valid HS256 JWT credentials (`VIEWER` / `ANALYST` / `OPERATOR` / `SERVICE`). |
| `INV-4` | **Zero dynamic SQL routes:** Zero dynamic SQL DDL/DML HTTP endpoints. |
| `INV-5` | **Explicit solver truth:** Non-optimal `cvxpy` solver statuses (`infeasible`, `unbounded`, `solver_error`) are persisted and returned verbatim with no fallback weights. |
| `INV-6` | **Truthful CI:** Full Python test suite, web checks, import-graph guard, env parity lint, and GPU-free replay evals gate CI and deployment. |
| `INV-7` | **Honest `READ_ONLY_DEMO`:** `ASTRAEUS_READ_ONLY_DEMO=true` blocks non-health mutations with `403` (`astraeus.api.read_only_demo`) and serves pre-seeded artifacts across all three pillars via `GET`. |
| `INV-8` | **Zero LLM-fabricated math:** Every numeric claim in agent outputs references a persisted deterministic tool-call ID; every text claim cites a retrieved `chunk_id` span; missing evidence triggers explicit refusal. |
| `INV-9` | **Zero stub tools or fake benchmarks:** Every agent tool executes real tested logic; every published metric maps to a committed, reproducible eval script. |

---

## Quick Start & Verification

### Prerequisites & Setup Notes

- **Tooling:** [`uv`](https://docs.astral.sh/uv/) (Python workspace & environment manager), Docker Engine with Compose plugin (plus NVIDIA Container Toolkit for GPU inference), and Node.js `20+`.
- **Python runtime:** Target runtime is **Python `3.13`** (`>=3.13,<3.14`). The current repository manifests ([`.python-version`](.python-version) and [`pyproject.toml`](pyproject.toml)) pin **`3.14.7`**, which `uv` provisions automatically during `make bootstrap`.
- **Command conventions:**
  - Always invoke Python tools via `uv run` (`pytest`, `ruff`, and `mypy` are not on global `PATH`).
  - Run Alembic commands from [`libs/db/`](libs/db/), never from the repository root.
  - Valid `ASTRAEUS_ENV` values ([`libs/config/astraeus_config/base.py`](libs/config/astraeus_config/base.py)): `local`, `ci`, `staging`, `prod` (never `production`).
  - `make dev` starts the local Compose stack using `timescale/timescaledb:2.15.0-pg16` with Grafana bound on host port `3000`. When running `apps/web` locally alongside `make dev`, pass a non-conflicting port (e.g., `npm run dev -- -p 3001`), and use `timescale/timescaledb-ha:pg16` when running `pgvector`-backed `uv run pytest -m integration`.

### Bootstrap & Local Stack

```bash
git clone https://github.com/SahilSatyam/Astraeus.git
cd Astraeus
make bootstrap
make dev
make smoke
make backfill SYMBOLS=SPY,AAPL,MSFT START=2024-01-01 END=2024-12-31
```

### Web Workbench (`apps/web/`)

All browser API fetches route through the Next.js BFF `/api/proxy/*` (never directly to `localhost:8000` or `/api/auth/*`). Pass `-p 3001` when running alongside `make dev`:

```bash
cd apps/web
npm ci        # peer resolution configured in apps/web/.npmrc
npm run dev -- -p 3001
```

### Database Migrations

```bash
cd libs/db && uv run alembic upgrade head
# Or from repo root: make migrate
```

### Verification Commands

```bash
# Python lint, formatting & strict typecheck
uv run ruff check . && uv run ruff format --check .
uv run mypy apps libs

# Policy & configuration guards
uv run python scripts/import_audit.py
uv run python scripts/env-lint.py

# Python tests (`uv run pytest` runs the full suite; `make test` runs `-m unit` only)
uv run pytest
uv run pytest -m integration   # requires timescale/timescaledb-ha:pg16 (TimescaleDB + pgvector)
```

```bash
# Web verification (from apps/web/)
cd apps/web
npm ci
npm test
npm run lint
./node_modules/.bin/tsc --noEmit --incremental false
npm run build
```

---

## Repository Map

- [`apps/api/`](apps/api/) — FastAPI HTTP service (`astraeus_api`, CPU-only target, unprefixed business routers, RFC 7807 errors, fail-closed JWT auth & `ReadOnlyDemoMiddleware`)
- [`apps/workers/`](apps/workers/) — Batch ingestion and backfill workers (`astraeus_workers`)
- [`apps/web/`](apps/web/) — Next.js `16.5.1` + React `19.3.1` + Tailwind `4` workbench UI & signed HS256 `/api/proxy/*` BFF
- [`libs/marketdata/`](libs/marketdata/), [`libs/universe/`](libs/universe/), [`libs/features/`](libs/features/), [`libs/portfolio/`](libs/portfolio/), [`libs/strategy/`](libs/strategy/), [`libs/regime/`](libs/regime/), [`libs/ensemble/`](libs/ensemble/) — **Pillar 1:** Classical quantitative finance suite
- [`libs/entities/`](libs/entities/), [`libs/altdata/`](libs/altdata/), [`libs/nlp/`](libs/nlp/), [`libs/rag/`](libs/rag/) — **Pillar 2:** GPU-accelerated NLP & bitemporal hybrid RAG
- [`libs/agent_runtime/`](libs/agent_runtime/) — **Pillar 3:** Bounded multi-agent orchestration, guardrails, evals & tool registry
- [`libs/domain/`](libs/domain/), [`libs/contracts/`](libs/contracts/), [`libs/config/`](libs/config/), [`libs/db/`](libs/db/), [`libs/auth/`](libs/auth/), [`libs/observability/`](libs/observability/) — Shared domain types, Pydantic DTOs, typed settings, async SQLAlchemy/Alembic, JWT/RBAC, OpenTelemetry/structlog/Prometheus
- [`infra/docker/`](infra/docker/) — Docker Compose topologies, Caddy reverse proxy, Prometheus/Grafana/Postgres configs
- [`scripts/`](scripts/) — Bootstrap, backfill/replay, import isolation (`import_audit.py`), env parity (`env-lint.py`), stack verification & DB backup scripts
- [`docs/`](docs/) — Public technical documentation and accepted ADRs

---

## Documentation

- **Architecture & Decisions:** [`docs/architecture-overview.md`](docs/architecture-overview.md) · [`docs/adr/0003-full-suite-quant-rag-langgraph-gpu.md`](docs/adr/0003-full-suite-quant-rag-langgraph-gpu.md) · [`docs/adr/0001-web-tooling-and-jose-jwt.md`](docs/adr/0001-web-tooling-and-jose-jwt.md) · [`docs/system-components.md`](docs/system-components.md)
- **Design, Data & APIs:** [`docs/domain-model.md`](docs/domain-model.md) · [`docs/data-flow.md`](docs/data-flow.md) · [`docs/api-reference.md`](docs/api-reference.md) · [`docs/database-guide.md`](docs/database-guide.md) · [`docs/design-system.md`](docs/design-system.md)
- **Stack, GPU & Operations:** [`docs/onboarding-guide.md`](docs/onboarding-guide.md) · [`docs/technology-stack.md`](docs/technology-stack.md) · [`docs/infrastructure-evaluation.md`](docs/infrastructure-evaluation.md) · [`docs/deployment-architecture.md`](docs/deployment-architecture.md) · [`docs/hosting-guide.md`](docs/hosting-guide.md) · [`docs/security-architecture.md`](docs/security-architecture.md) · [`docs/observability.md`](docs/observability.md) · [`docs/runbooks.md`](docs/runbooks.md) · [`docs/troubleshooting-guide.md`](docs/troubleshooting-guide.md)
- **Contributors, Security & License:** [`CONTRIBUTING.md`](CONTRIBUTING.md) · [`SECURITY.md`](SECURITY.md) · [`LICENSE`](LICENSE)
