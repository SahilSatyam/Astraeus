# Onboarding Guide

Status tags are defined in [architecture-overview.md](architecture-overview.md).

## What Astraeus Is

A strictly analysis-only **Quantitative Research, GPU Hybrid RAG/NLP & Multi-Agent Workbench** built as a flagship resume and engineering showcase ([ADR-0003](adr/0003-full-suite-quant-rag-langgraph-gpu.md)).

1. **Classical Quantitative Finance (Full Suite):** PIT market data, `cvxpy` portfolio optimization & shadow-price diagnostics, VaR/CVaR & crisis stress tests, Brinson-Fachler + FF5+MOM attribution, cost-honest backtesting (walk-forward / purged CV, corrected PSR/DSR), and chronological HMM regime detection.
2. **GPU-Accelerated NLP & Bitemporal Hybrid RAG:** Real SEC EDGAR filings (`knowledge_ts` = acceptance date), **RTX 4050 (6 GB VRAM)** FP16 FinBERT + `bge-base-en-v1.5` + `bge-reranker-base`, BM25 + `pgvector` HNSW hybrid retrieval with RRF, and committed evals.
3. **Bounded Multi-Agent Orchestration (`LangGraph`):** PostgreSQL-checkpointed (`PostgresSaver`) graphs calling deterministic quant + RAG tools with step/cost caps, `<untrusted_data>` sandboxing, citation verification (`INV-8`), and UI step traces.

Read first, in order:
1. [ADR-0003](adr/0003-full-suite-quant-rag-langgraph-gpu.md) — active architecture, RTX 4050 VRAM budget, Python `3.13`, LangGraph, `INV-1`..`INV-9`.
2. [architecture-overview.md](architecture-overview.md) — milestone status (`M0`–`M5`), topology, and binding decisions (`AD-1`..`AD-10`).

## Prerequisites

| Tool | Current on `main` | Target (`ADR-0003`, M0) |
|---|---|---|
| Python (`uv` managed) | `3.14.7` (`.python-version`) | **`3.13`** (`AD-10`) |
| `uv` | `0.12.17` | `0.12.17` |
| Docker Desktop / Engine | Current | Current (+ NVIDIA Container Toolkit for `--profile gpu`) |
| GPU (optional for CI/UI) | — | **NVIDIA RTX 4050 (6 GB VRAM)** for `gpu-worker` & optional `ollama` |
| Node.js | 20+ | 20+ |

Always run Python tools through `uv run` — `pytest`, `ruff`, and `mypy` are not on global `PATH`.

## Local Setup (Works Today for Core Dev)

```bash
git clone <repo> && cd Astraeus
make bootstrap
make dev
make backfill SYMBOLS=SPY,AAPL,MSFT START=2024-01-01 END=2024-12-31
cd apps/web && npm ci --legacy-peer-deps && npm run dev
```

*(Note: until M0 completes, `make dev` still boots legacy compose services and pins Python `3.14.7`.)*

## Repository Map

| Path | Contents |
|---|---|
| `apps/api/astraeus_api/` | FastAPI HTTP service (target: slim CPU-only, `<= 800 MB`) |
| `apps/web/src/app/` | Next.js 16 UI + HS256 BFF proxy (`/api/proxy/*`) |
| `apps/workers/` | CPU market-data seed / backfill workers (GPU profile added in M3) |
| `libs/{marketdata,universe,features,portfolio,strategy,regime,ensemble}/` | **Pillar 1:** Classical quant (full suite) |
| `libs/{entities,altdata,nlp,rag}/` | **Pillar 2:** GPU NLP & bitemporal hybrid RAG |
| `libs/agent_runtime/` | **Pillar 3:** LangGraph multi-agent orchestration `(rebuild in M4)` |
| `libs/{config,auth,contracts,domain,db,observability}/` | Shared platform libraries |
| `libs/recommender/` | `[Pruned / Removed]` — delete in M0 (`INV-1`) |
| `company/` | Project intent, showcase goals, dated decisions |
| `docs/` | Architecture, ADRs, ops, and guides (`docs/archive/` holds retired docs) |

## Verification Suite

```bash
uv run ruff check . && uv run ruff format --check .
uv run mypy apps libs
uv run python scripts/import_audit.py
uv run python scripts/env-lint.py
uv run pytest                        # full suite; `make test` only runs `-m unit`
```

Integration tests (requires `timescale/timescaledb-ha:pg16`): `uv run pytest -m integration`.
Web (from `apps/web/`): `npm ci --legacy-peer-deps && npm test && npm run lint && ./node_modules/.bin/tsc --noEmit --incremental false && npm run build`.

## Key Conventions

- Branch off `main`, squash merge, Conventional Commits (`<type>: <subject>` under 70 chars).
- Write an ADR (`docs/adr/NNNN-*.md` with `**Status**: ...`) before changing top-level deps, naming, error/logging schemas, or top-level dirs.
- Valid `ASTRAEUS_ENV` values: `local`, `ci`, `staging`, `prod` — never `production`.
- Mount FastAPI routers unprefixed; browser calls go through `/api/proxy/*` only.
- Run Alembic from `libs/db/`, never repo root.
- Never put `datetime`, `date`, or `Decimal` inside `if TYPE_CHECKING:` in `libs/contracts/` (`AD-6`).
- Pair `event_ts` and `knowledge_ts` (`UTC TIMESTAMPTZ`) across **both** market/feature rows and filings (`INV-2`).
- Surface raw `cvxpy` solver status with no fallback weights (`INV-5`).
- Zero LLM-fabricated math (`INV-8`), zero stub tools or fake benchmarks (`INV-9`).
