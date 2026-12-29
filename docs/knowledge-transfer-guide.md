# Knowledge Transfer Guide

Status tags are defined in [architecture-overview.md](architecture-overview.md). Handover summary aligned to [ADR-0003](adr/0003-full-suite-quant-rag-langgraph-gpu.md) (2026-12-29).

## What Astraeus Is

A **strictly analysis-only resume flagship** proving real systems depth across three pillars:

1. **Classical Quantitative Finance (Full Suite):** PIT market data, `cvxpy` optimization & infeasibility/shadow-price diagnostics, VaR/CVaR & crisis stress overlays, Brinson-Fachler + FF5+MOM attribution, cost-honest backtesting (walk-forward / purged CV, corrected PSR/DSR), and chronological HMM regime detection.
2. **GPU-Accelerated NLP & Bitemporal Hybrid RAG:** Real SEC EDGAR filings with filing-date `knowledge_ts`, **RTX 4050 (6 GB VRAM)** FP16 FinBERT sentiment, `bge-base-en-v1.5` embeddings, `bge-reranker-base` reranking, BM25 + `pgvector` HNSW hybrid search with RRF, and committed Recall@k / MRR / faithfulness benchmarks.
3. **Bounded Multi-Agent Orchestration (`LangGraph`):** PostgreSQL-checkpointed (`PostgresSaver`) state graphs calling real deterministic quant + RAG tools, enforcing step/cost caps, `<untrusted_data>` prompt-injection sandboxing, citation/math verification (`INV-8`), and UI step traces.

## Key Decisions & Where They Live

| Topic | Location |
|---|---|
| Active scope & showcase decision | [`company/decisions/2026-12-29-resume-flagship-architecture.md`](../company/decisions/2026-12-29-resume-flagship-architecture.md) |
| Active architecture ADR (`AD-1`..`AD-10`, `INV-1`..`INV-9`) | [ADR-0003](adr/0003-full-suite-quant-rag-langgraph-gpu.md) |
| Web tooling pins & direct `jose` dep | [ADR-0001](adr/0001-web-tooling-and-jose-jwt.md) |
| Superseded `cvxpy`-only pivot (history) | [ADR-0002](adr/0002-cvxpy-constraint-stress-studio-pivot.md) |
| Pre-realignment codebase defect audit (historical) | [strategic-evolution-baseline.md](strategic-evolution-baseline.md) |

## Milestone Status

| Milestone | Scope | Status |
|---|---|---|
| **M0** | Python `3.13` pin, `timescale/timescaledb-ha:pg16`, `.env.prod` gitignore, slim API vs `gpu-worker`, prune `recommender`/BERTopic/Redis/MinIO/Celery, full CI + `deploy.yml` gate | Auth/contracts/BFF/SQL fixes merged; rest open |
| **M1** | PIT data fixes + `libs/portfolio` bug fixes + `/portfolio/*` studio | Open |
| **M2** | `libs/strategy` & `libs/regime` fixes + `/backtests`, `/regime` | Open |
| **M3** | `gpu-worker` (RTX 4050 6 GB), real EDGAR ingest, hybrid RAG join fix, committed evals | Open |
| **M4** | `LangGraph` + `PostgresSaver`, zero-stub tools, `INV-8` verifier, `LLMProvider`, UI trace inspector | Open |
| **M5** | `compose.prod.yml` / `Caddyfile` fixes, encrypted backups + restore drill, seeded CPU-only `READ_ONLY_DEMO` | Demo guard live; rest open |

## Open Decisions to Close During Implementation

| ID | Decision | Needed by |
|---|---|---|
| `OD-1` | Default open-source `cvxpy` solver (`CLARABEL`, `HIGHS`, `SCS`) via benchmark | M1 |
| `OD-2` | Reuse or replace phase 4 tables (`target_portfolios`, `risk_reports`, etc.) | M1 |
| `OD-3` | Retain `libs/ensemble` as deterministic comparison module or fold into `libs/strategy` | M2 |
| `OD-4` | Exact local 3B–4B `Q4_K_M` Ollama model tag (VRAM benchmarked on RTX 4050) | M4 |
| `OD-5` | Single-operator auth bootstrap mechanism (env-hashed credentials vs user table) | M0 |

## Critical Gotchas

- `make test` runs only `-m unit` (238/940 tests). Always run `uv run pytest`.
- Run Alembic from `libs/db/`, never from repo root.
- `202605291600_phase5_altdata_nlp.py` **silently skips** `pgvector` when the Postgres image lacks it — always use `timescale/timescaledb-ha:pg16` (`AD-2`).
- `.env.prod` is **not** in `.gitignore` on `main` yet — fix in M0 before creating it.
- Do **not** load CUDA `torch` in `apps/api` or run a 7B+ local LLM alongside NLP models on the 6 GB RTX 4050 (`AD-9`).
- Never let an LLM fabricate quantitative numbers (`INV-8`) or ship stub tools / unverified metrics (`INV-9`).
