# Astraeus

Strictly analysis-only **Quantitative Research, GPU Hybrid RAG/NLP & Multi-Agent Workbench** built as a flagship engineering showcase ([ADR-0003](docs/adr/0003-full-suite-quant-rag-langgraph-gpu.md)).

> **Scope (`INV-1`):** Strictly **analysis-only** — zero order submission, broker credentials, OMS, live/paper trading, or opaque buy/sell trade recommendations.

---

## Three Showcase Pillars

1. **Classical Quantitative Finance (Full Suite):** Point-in-time (PIT) market data (`event_ts` + `knowledge_ts`), `cvxpy` portfolio optimization (`MVO`, `Black-Litterman`, `CVaR`, `ERC`, `HRP`) with explicit solver/infeasibility diagnostics (`INV-5`), VaR/CVaR & crisis stress overlays, Brinson-Fachler + FF5+MOM attribution, cost-honest backtesting (walk-forward / purged CV, corrected PSR/DSR), and chronological HMM regime detection.
2. **GPU-Accelerated NLP & Bitemporal Hybrid RAG:** Real SEC EDGAR 10-K/10-Q/8-K filings with filing-date `knowledge_ts`, FP16 inference on an **NVIDIA RTX 4050 (6 GB VRAM)** (`ProsusAI/finbert`, `BAAI/bge-base-en-v1.5`, `BAAI/bge-reranker-base`) inside an isolated `gpu-worker`, BM25 (Postgres `GIN` FTS) + `pgvector` HNSW hybrid retrieval with RRF, and committed Recall@k / MRR / faithfulness benchmarks.
3. **Bounded Multi-Agent Orchestration (`LangGraph`):** Stateful, PostgreSQL-checkpointed (`PostgresSaver`) graphs calling real deterministic quant + RAG tools (zero stubs), enforcing step/cost budget caps, `<untrusted_data>` prompt-injection sandboxing, citation + math verification (`INV-8`), explicit refusal on missing evidence/infeasible solves, and replayable UI step traces.

---

## Honest Status Matrix (as of `main` + `ADR-0003`)

No fabricated benchmarks (`INV-9`). Every metric published here will link to a committed, runnable eval script as milestones complete.

| Capability | Status | Details |
|---|---|---|
| **API Auth, Demo Guard & BFF** | Live | Fail-closed HS256 JWT auth, RBAC, RFC 7807 errors, `ReadOnlyDemoMiddleware`, dynamic-SQL routes removed, repaired Next.js 16 shell & signed `/api/proxy/*` BFF ([ADR-0001](docs/adr/0001-web-tooling-and-jose-jwt.md)) |
| **Market Data & Features** | Live (fixes `M1`) | Yahoo/Polygon/Alpaca/FRED adapters, SHA-256 lineage, DLQ, gap detection, read-only `/features`. Geometric dividend adj, `universe.members()` PIT fix & feature table retrieval fix planned in `M1` |
| **Portfolio & `cvxpy` Risk Engine** | Library only (`M1`) | `libs/portfolio` exists; zeroed factor betas, VaR unit scale, `FallbackExecutor` disablement, shadow-price diagnostics & `/portfolio/*` API/UI planned in `M1` |
| **Backtesting & HMM Regime Lab** | Library only (`M2`) | `libs/strategy` & `libs/regime` exist with known defects; fixes, walk-forward/purged CV, corrected PSR/DSR & `/backtests` `/regime` routes planned in `M2` |
| **GPU NLP & Hybrid RAG** | Planned (`M3`) | `gpu-worker` (RTX 4050 6 GB FP16), full EDGAR text ingest with filing-date `knowledge_ts`, BM25 join fix, `pgvector` HNSW on `timescale/timescaledb-ha:pg16`, committed retrieval evals |
| **LangGraph Multi-Agent** | Planned (`M4`) | Rebuild `libs/agent_runtime` on **LangGraph** + `PostgresSaver`; zero-stub tools, `LLMProvider` (local 3B–4B Q4_K_M Ollama / cloud API / CI `replay`), `INV-8` verifier & UI trace viewer |
| **Python `3.13` & Truthful CI** | Planned (`M0`) | Pin workspace from `3.14.7` to **`3.13`**, decouple CUDA `torch` from `apps/api`, prune `recommender`/BERTopic/Redis/MinIO/Celery, run full `pytest` + web checks in CI, gate `deploy.yml` |
| **Hosted `READ_ONLY_DEMO`** | Planned (`M5`) | Single CPU VPS running pre-seeded Postgres snapshots (`GET` browsable across all 3 pillars; `403` on mutations; zero live LLM spend) |

---

## Target Architecture

```mermaid
flowchart LR
    User["Reviewer / Operator"] -->|"HTTPS"| Caddy["Caddy (prod)"]
    Caddy -->|"/ and /api/auth/*"| Web["apps/web: Next.js 16 + BFF proxy"]
    Caddy -->|"/api/v1/* (stripped)"| API["apps/api: FastAPI (Python 3.13, CPU-only)"]
    Web -->|"HS256 JWT <= 300 s"| API
    API --> PG[("PostgreSQL 16\ntimescale/timescaledb-ha:pg16\nTimescaleDB + pgvector + PostgresSaver")]
    API -->|"LangGraph"| LLM["LLMProvider\n(Ollama 3B-4B / Cloud API / Replay)"]
    GPU["gpu-worker (profile: gpu)\nRTX 4050 6 GB FP16"] -->|"FinBERT, BGE, reranker"| PG
    Workers["apps/workers (CPU)"] --> PG
```

- **No Redis, MinIO, Celery, Kubernetes, Kafka/Redpanda, CrewAI, or A2A** in core ([ADR-0003](docs/adr/0003-full-suite-quant-rag-langgraph-gpu.md)).
- Full documentation index lives under [`docs/`](docs/architecture-overview.md) and [`company/`](company/company.md).

---

## Engineering Invariants (`INV-1`..`INV-9`)

| ID | Rule |
|---|---|
| `INV-1` | Strictly analysis-only (no trading, brokers, OMS, or `libs/recommender`) |
| `INV-2` | Bitemporal PIT (`event_ts` + `knowledge_ts` UTC `TIMESTAMPTZ`) on market, feature, **and** filing/news rows |
| `INV-3` | Fail-closed JWT auth & RBAC outside `local` |
| `INV-4` | Zero dynamic SQL DDL/DML HTTP routes |
| `INV-5` | Surface raw non-optimal `cvxpy` solver status with no fallback weights |
| `INV-6` | Truthful CI (full Python suite + web checks + replay evals; `deploy.yml` gated) |
| `INV-7` | Honest `READ_ONLY_DEMO` (`403` on mutations; pre-seeded artifacts browsable via `GET`) |
| `INV-8` | Zero LLM-fabricated math (every number cites a tool run ID; every text claim cites a `chunk_id`) |
| `INV-9` | Zero stub tools or fake benchmarks (every metric maps to a committed eval script) |

---

## Quick Start (Current `main`)

> **Pre-`M0` note:** `main` still pins Python **`3.14.7`** (`.python-version`) and boots legacy Compose services until Milestone `M0` migrates the workspace to **Python `3.13`** and `timescale/timescaledb-ha:pg16`.

```bash
git clone https://github.com/SahilSatyam/Astraeus.git
cd Astraeus
make bootstrap
make dev
make backfill SYMBOLS=SPY,AAPL,MSFT START=2024-01-01 END=2024-12-31
```

Web UI (always talks to FastAPI through `/api/proxy/*`, never directly to `localhost:8000`):

```bash
cd apps/web
npm ci --legacy-peer-deps
npm run dev
```

Verification:

```bash
uv run ruff check . && uv run ruff format --check .
uv run mypy apps libs
uv run python scripts/import_audit.py && uv run python scripts/env-lint.py
uv run pytest                          # full suite (`make test` only runs `-m unit`)
```

See [docs/onboarding-guide.md](docs/onboarding-guide.md), [docs/deployment-architecture.md](docs/deployment-architecture.md), and [docs/troubleshooting-guide.md](docs/troubleshooting-guide.md) for full setup and ops details.

---

## Documentation Index

- **Architecture & Decisions:** [ADR-0003](docs/adr/0003-full-suite-quant-rag-langgraph-gpu.md) · [ADR-0001](docs/adr/0001-web-tooling-and-jose-jwt.md) · [architecture-overview.md](docs/architecture-overview.md) · [company.md](company/company.md)
- **Design & Contracts:** [domain-model.md](docs/domain-model.md) · [data-flow.md](docs/data-flow.md) · [api-reference.md](docs/api-reference.md) · [database-guide.md](docs/database-guide.md) · [system-components.md](docs/system-components.md)
- **Stack, GPU & Ops:** [technology-stack.md](docs/technology-stack.md) · [infrastructure-evaluation.md](docs/infrastructure-evaluation.md) · [deployment-architecture.md](docs/deployment-architecture.md) · [hosting-guide.md](docs/hosting-guide.md) · [security-architecture.md](docs/security-architecture.md) · [observability.md](docs/observability.md) · [runbooks.md](docs/runbooks.md)
- **Contributors & Handover:** [CONTRIBUTING.md](CONTRIBUTING.md) · [SECURITY.md](SECURITY.md) · [knowledge-transfer-guide.md](docs/knowledge-transfer-guide.md) · [strategic-evolution-baseline.md](docs/strategic-evolution-baseline.md) *(historical defect audit)*
