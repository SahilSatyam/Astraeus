# Astraeus

## Purpose

- **What it is:** A strictly analysis-only **Quantitative Research, GPU Hybrid RAG/NLP & Multi-Agent Workbench** built as a **flagship resume and engineering showcase**.
- **Three core showcase pillars:**
  1. **Classical Quantitative Finance (Full Suite):** Point-in-time (PIT) market data, `cvxpy` portfolio optimization with explicit infeasibility/shadow-price diagnostics, VaR/CVaR & crisis stress testing, Brinson-Fachler + FF5+MOM attribution, cost-honest backtesting (walk-forward / purged CV, corrected PSR/DSR), and chronological HMM regime detection.
  2. **GPU-Accelerated NLP & Bitemporal Hybrid RAG:** Real SEC EDGAR filings with filing-date `knowledge_ts`, local RTX 4050 (6 GB VRAM) FP16 FinBERT sentiment + BGE embeddings + cross-encoder reranking, BM25 + `pgvector` HNSW hybrid retrieval with RRF, and reproducible Recall@k / MRR / faithfulness benchmarks.
  3. **Bounded Multi-Agent Orchestration (LangGraph):** Stateful, PostgreSQL-checkpointed LangGraph research workflows calling real deterministic quant + RAG tools (zero stubs), enforcing step/cost budgets, `<untrusted_data>` prompt-injection sandboxing, citation verification, explicit refusal on missing evidence/infeasible solves, and inspectable step traces.
- **Who evaluates it:** Hiring managers, senior quant engineers, ML/AI systems engineers, and technical reviewers inspecting the GitHub repository and live `READ_ONLY_DEMO`.
- **Hard boundary (`INV-1`):** Strictly analysis-only. Zero live or paper trading, broker credentials, OMS, order submission, or opaque buy/sell recommender outputs.

## Stage

- **Current state (2026-12-29):** Realigned from the superseded `cvxpy`-only pivot (`ADR-0002`) to the full-suite 3-pillar showcase (`ADR-0003`). **Code is not finished yet** — documentation is being locked down first before executing Milestones M0 → M5.
- **Already merged on `main`:** PRs #123–#124 (fail-closed API auth, RFC 7807 errors, `ReadOnlyDemoMiddleware`, dynamic-SQL route removal, repaired Next.js shell, signed HS256 BFF proxy).
- **Still pending (`M0`–`M5`):** Python `3.13` pin, `timescale/timescaledb-ha:pg16` (`pgvector`) alignment, slim API vs. `gpu-worker` split, dead-bloat pruning (`recommender`, BERTopic, Redis, MinIO), truthful CI gating, quant math/PIT fixes, full backtest/regime wiring, real EDGAR RAG corpus + evals, LangGraph + `PostgresSaver` graph, and live `READ_ONLY_DEMO`.

## Metrics & Targets

- **Users / revenue:** N/A — self-funded open-source resume project. No fundraising, billing, or multi-tenancy goals.
- **Engineering quality bar:** Measured exclusively by reproducible repo artifacts — full Python + web CI pass (`INV-6`), quant fixture parity within `1e-6`, committed RAG Recall@k / MRR / faithfulness benchmarks, and zero-stub LangGraph tool + prompt-injection + cost-cap tests (`INV-8`, `INV-9`).

## Hardware & Budget

- **Primary dev / GPU host:** Local machine with **NVIDIA RTX 4050 (6 GB VRAM)**. Heavy NLP/embedding/reranking runs in an isolated `gpu-worker` container profile; local 3B–4B quantized synthesis LLM (Ollama) is optional alongside cloud API or CI replay fixtures.
- **Optional hosted demo:** Single CPU VPS (2–4 vCPU, 4–8 GB RAM, ~$30–$50/month estimate from `docs/infrastructure-evaluation.md`) serving pre-seeded PostgreSQL snapshots under `ASTRAEUS_READ_ONLY_DEMO=true` — no GPU or paid LLM key needed to serve reviewers.

## Documents

- [`decisions/2026-12-29-resume-flagship-architecture.md`](decisions/2026-12-29-resume-flagship-architecture.md) — Active project scope & showcase decision (`Review: 2027-03-31 · open`).
- [`decisions/2026-12-06-cvxpy-stress-studio-pivot.md`](decisions/2026-12-06-cvxpy-stress-studio-pivot.md) — Superseded `cvxpy`-only pivot (history only).

## History

- **2026-12-05:** Founder made Astraeus strictly analysis-only (removed OMS, brokers, execution, live/paper trading).
- **2026-12-06:** Temporary pivot (`ADR-0002`) narrowed scope to a `cvxpy`-only solo-analyst studio, pruning multi-agent, NLP, and RAG.
- **2026-12-29:** Founder realigned the record (`ADR-0003`) to the true goal: a **resume flagship showcasing classical quant (full suite), GPU hybrid RAG/NLP on an RTX 4050 6 GB, and LangGraph multi-agent orchestration**, pinned to **Python `3.13`**, while preserving analysis-only and all engineering integrity invariants.
