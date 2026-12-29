# Decision: Reframe Astraeus as a Full-Suite Quant, Hybrid RAG/NLP & Multi-Agent Engineering Showcase

**Date:** 2026-12-29
**Status:** accepted (supersedes `2026-12-06-cvxpy-stress-studio-pivot.md`; preserves the 2026-12-05 analysis-only boundary)

**Question:** What is the real purpose and scope of Astraeus before further implementation resumes?

**Options considered:**

1. Keep the narrow `cvxpy`-only stress-test studio pivot (`2026-12-06`) and prune multi-agent, RAG, NLP, backtesting, and HMM regime modules.
2. Build a startup-style SaaS targeting paying solo quants.
3. Reframe Astraeus explicitly as a **flagship resume and engineering showcase** demonstrating three deeply implemented, strictly analysis-only pillars: **classical quantitative finance (full suite)**, **GPU-accelerated NLP & bitemporal hybrid RAG**, and **bounded multi-agent orchestration (LangGraph)**.

**Choice and why:** **Option 3.** The 2026-12-06 pivot assumed Astraeus needed to compete as a standalone solo-quant product and pruned the exact systems the project exists to demonstrate. Honest alignment beats building toward the wrong target:

- **Primary goal:** Engineering showcase / resume flagship for senior quant, ML, and AI-systems evaluators.
- **Hard boundary retained (`INV-1`):** Strictly analysis-only — no order submission, broker credentials, OMS, kill-switches, live/paper trading, or opaque buy/sell trade recommendations (`libs/recommender`).
- **Hardware constraint:** Designed to run and train/infer locally on a **single NVIDIA RTX 4050 (6 GB VRAM)** with explicit VRAM budgets and container isolation so `apps/api` stays slim.
- **Runtime standardization:** Pin the entire Python workspace to **Python `3.13`** for mature binary wheels across PyTorch CUDA, spaCy, `sentence-transformers`, `cvxpy`, `hmmlearn`, and LangGraph.
- **Orchestration choice:** **LangGraph** with persisted PostgreSQL checkpointer (`PostgresSaver`) — chosen over CrewAI (opaque role-play loops) and A2A (unnecessary network hop on a single host).
- **Still pruned:** Live/paper trading, `libs/recommender`, BERTopic/UMAP/HDBSCAN topic sprawl, Redis, MinIO, Celery, Kubernetes, and Kafka/Redpanda.

**Expected outcome:** A cohesive, verifiable, zero-stub codebase backed by committed eval scripts across all three pillars:

1. **Classical Quant (Full Suite):** PIT market data, `cvxpy` portfolio optimization & shadow-price diagnostics, VaR/CVaR & crisis stress tests, Brinson-Fachler + FF5+MOM attribution, cost-honest vectorized/event-driven backtesting (with walk-forward / purged CV and corrected PSR/DSR), and chronological HMM regime detection.
2. **GPU NLP & Bitemporal Hybrid RAG:** Real SEC EDGAR 10-K/10-Q/8-K filings with filing-date `knowledge_ts`, FinBERT sentiment, `bge-base-en-v1.5` embeddings, `bge-reranker-base` cross-encoder reranking (running on RTX 4050 6 GB), BM25 + `pgvector` HNSW hybrid retrieval with RRF, and reproducible Recall@k / MRR / citation-faithfulness benchmarks.
3. **Bounded Multi-Agent Orchestration (LangGraph):** Persisted Postgres graph state, real deterministic tool calls into Quant + RAG engines (zero stub tools), step/cost budget caps, prompt-injection sandboxing (`<untrusted_data>`), explicit refusal when evidence is missing or solvers are `infeasible`, and replayable UI step traces.

See [ADR-0003](../../docs/adr/0003-full-suite-quant-rag-langgraph-gpu.md) for binding architectural decisions (`AD-1`..`AD-10`) and invariants (`INV-1`..`INV-9`).

**Kill criteria / exit gates:** Re-scope a sub-component only if (a) it cannot fit reliably inside the 6 GB RTX 4050 VRAM budget without degrading latency/accuracy, (b) it cannot be tested end-to-end with committed reproducible evals (no stubs or unverifiable benchmarks), or (c) it breaks CI reproducibility without a GPU.

Review: 2027-03-31 · open
