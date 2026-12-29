# 0003 — Full-Suite Quant, GPU Hybrid RAG/NLP, and LangGraph Multi-Agent Architecture

**Status**: accepted
**Date**: 2026-12-29

## Context

`ADR-0002` narrowed Astraeus to a `cvxpy`-only stress-test studio by optimizing for standalone solo-analyst market fit, pruning multi-agent orchestration, NLP, RAG, and `pgvector`, and deferring backtesting and HMM regime detection.

That decision contradicted the founder's actual objective (`company/decisions/2026-12-29-resume-flagship-architecture.md`): **Astraeus is a flagship resume and engineering showcase built to demonstrate three pillars together** — while remaining strictly analysis-only (`INV-1`):

1. **Classical quantitative finance (full suite):** PIT market data, `cvxpy` optimization & constraint diagnostics, risk/stress/attribution, cost-honest backtesting, and HMM regime detection.
2. **GPU-accelerated NLP & bitemporal hybrid RAG:** Real SEC EDGAR filings with filing-date `knowledge_ts`, local transformer inference on the founder's **NVIDIA RTX 4050 (6 GB VRAM)**, BM25 + `pgvector` HNSW hybrid retrieval with RRF, and reproducible retrieval/faithfulness evals.
3. **Bounded multi-agent orchestration:** Stateful, persisted, tool-grounded research graphs coordinating the deterministic quant and RAG layers with explicit refusal, cost caps, and prompt-injection sandboxing.

Additionally, pinning the workspace to Python `3.14` introduced C-extension wheel incompatibilities across PyTorch CUDA, spaCy, `sentence-transformers`, and ML libraries, while `compose.prod.yml` / `compose.yml` used `timescale/timescaledb:2.15.0-pg16` (lacking `pgvector`).

## Decision

1. **Supersede `ADR-0002`** while retaining every valid engineering invariant (`INV-1`..`INV-7`) and adding `INV-8` and `INV-9` (below).
2. **Pin the entire Python workspace to Python `3.13`** (`requires-python = ">=3.13,<3.14"`, `.python-version = "3.13"`, Ruff `py313`, mypy `3.13`, CI `uv python install 3.13`). Code/manifest updates execute in Milestone M0.
3. **Select `LangGraph` (+ `PostgresSaver`) for multi-agent orchestration (`AD-8`).**
   - Chosen over **CrewAI** (opaque role-play prompts, weak determinism for financial auditing) and **A2A** (network-boundary overhead unjustified for a single-host modular monolith; deferred as a future interoperability note).
   - Use thin `langchain-core` tool/message primitives only where LangGraph requires them — avoid legacy LangChain chain abstractions.
   - Persist graph state and checkpoints in PostgreSQL so runs survive restarts, replay deterministically, and expose step-by-step traces in the UI.
4. **Target an explicit RTX 4050 (6 GB VRAM) hardware budget with service isolation (`AD-9`).**
   - Keep `apps/api` **slim and CPU-only** (no CUDA `torch` wheel in the API image; target `<= 800 MB`).
   - Isolate CUDA PyTorch, FinBERT, BGE embeddings, and cross-encoder reranking in a dedicated **`gpu-worker` service** (Compose profile `gpu`) using FP16 sequential/batched execution.
   - **Canonical embedding dimension:** Lock **`BAAI/bge-base-en-v1.5` (`vector(768)`)** as the single embedding model and `pgvector` column dimension across indexing and query paths (replacing the legacy `384-d` `bge-small-en-v1.5` default in `M3`).
   - **Query-time inference RPC (`api → gpu-worker`):** Expose internal-only HTTP endpoints on `gpu-worker` (`POST /internal/embed`, `POST /internal/rerank`, `GET /healthz`, never published by Caddy) configured via `ASTRAEUS_GPU_WORKER_URL`. When unreachable, `POST /rag/search` degrades **explicitly** to Postgres FTS/BM25-only (`retrieval_mode: "bm25_fallback"`) — never silently faking hybrid scores and never pulling ONNX/CUDA into `apps/api`.
   - **Async job queue (`gpu_jobs`):** `POST /altdata/ingest` enqueues rows into a PostgreSQL `gpu_jobs` table claimed atomically by `gpu-worker` via `SELECT ... FOR UPDATE SKIP LOCKED` with lease timeouts and retry caps — keeping zero Redis/Celery dependencies (`AD-2`).
   - Run synthesis LLMs through a clean `LLMProvider` protocol supporting: (a) local quantized 3B–4B model via **Ollama** (`local-llm` profile, Q4_K_M ~2.5–3.0 GB VRAM), (b) optional **cloud API key** (Anthropic/OpenAI/Gemini), and (c) **deterministic replay/fixture provider** for CI and public demos.
5. **Standardize PostgreSQL on `timescale/timescaledb-ha:pg16` (`AD-2`).**
   - Ships **both** TimescaleDB **and** `pgvector` natively across local, CI, and prod — removing custom Dockerfile compilation and eliminating silent degradation in migration `202605291600_phase5_altdata_nlp.py` (which currently skips `vector` when absent).
   - Keep Redis, MinIO, Celery, Kubernetes, and Kafka/Redpanda **out of core**. LangGraph checkpoints, rate-limit state (in-memory for single-process v1), and raw EDGAR filing blobs (local volume or compressed Postgres rows) require zero extra stateful daemons.
6. **Retain all four classical quant subsystems in scope (`AD-1`).**
   - Keep and complete: `libs/marketdata`, `libs/universe`, `libs/features`, `libs/portfolio`, `libs/strategy`, `libs/regime`, plus `libs/entities`, `libs/altdata`, `libs/nlp`, `libs/rag`, `libs/agent_runtime`.
   - Explicitly **keep pruned**: `libs/recommender` (opaque buy/sell picks; violates analysis-only spirit), `topic_refit` / BERTopic / UMAP / HDBSCAN sprawl, `apps/api/routes/recommender.py`, trading/OMS/broker code, and unbacked placeholder web shells.
   - Resolve `libs/ensemble` disposition in M2: fold deterministic signal blending into `libs/strategy` or retain strictly for backtest comparisons — never leave unwired dead code.
7. **Resolve the `READ_ONLY_DEMO` contract for evaluators (`AD-5`, `INV-7`).**
   - `ASTRAEUS_READ_ONLY_DEMO=true` blocks all DB-mutating methods (`POST`/`PUT`/`PATCH`/`DELETE`) with `403` (`astraeus.api.read_only_demo`).
   - Evaluators experience **all three pillars** anonymously via pre-seeded, persisted PostgreSQL artifacts served on `GET`: market-data health, portfolio optimization & tearsheets, backtest/regime runs, RAG hybrid-search traces with `chunk_id` citations, and full replayable LangGraph run transcripts.
   - Optional stateless interactive preview (`GET` or explicit allowlisted compute-only endpoint with cached results and strict rate limit) is gated on M5 and never allows arbitrary LLM spend or DB writes.
8. **Add two showcase-integrity invariants:**
   - **`INV-8` (Zero LLM-fabricated math):** Every numeric figure in an agent-generated brief must reference a persisted deterministic quant tool-call ID; every factual text claim must cite a retrieved `chunk_id` span. Insufficient evidence triggers explicit refusal.
   - **`INV-9` (Zero stub tools or fake benchmarks):** Every LangGraph tool executes real tested logic; every metric published in `README.md` or docs maps to a committed, reproducible eval script.

## Alternatives Considered

| Option | Why rejected |
|---|---|
| Keep `ADR-0002` (`cvxpy`-only studio) | Actively deletes two of the three resume pillars (multi-agent + NLP/RAG) and defers backtesting/HMM. |
| Stay on Python `3.14` with sidecar ML | Ongoing wheel friction across `torch`, `spacy`, `sentence-transformers`, `hmmlearn`, and LangGraph outweighs 3.14 benefits. |
| CrewAI orchestration | Role-playing abstractions obscure branching logic, error handling, budget enforcement, and checkpoint replay. |
| A2A multi-service agent protocol | Adds cross-service discovery/serialization complexity with no architectural payoff on a single-host showcase. |
| Bundle CUDA `torch` into `apps/api` | Bloats API image to multiple GB, slows API startup, and prevents slim CPU-only deployment for CI/demo. |
| Run 7B–8B local LLM + all NLP models resident | Exceeds RTX 4050 6 GB VRAM ceiling and causes OOM crashes. |

## VRAM Budget — RTX 4050 (6 GB)

| Component | Model | Precision / Mode | Approx. VRAM | Co-residence |
|---|---|---|---|---|
| Sentiment | `ProsusAI/finbert` | FP16 (batch worker) | ~0.45 GB | Runs in `gpu-worker` |
| Dense Embeddings | `BAAI/bge-base-en-v1.5` (768-d) | FP16 (batch worker) | ~0.25 GB | Runs in `gpu-worker` |
| Cross-Encoder Reranker | `BAAI/bge-reranker-base` | FP16 (top-20 → top-5) | ~0.55 GB | Runs in `gpu-worker` |
| NER / Entity Linking | `en_core_web_sm` (spaCy) | CPU | 0 GB | CPU |
| Activations + CUDA ctx | PyTorch batching (`batch_size` tuned) | Dynamic | ~0.8–1.2 GB | Peak batch ≈ **2.5–3.0 GB** |
| Local Synthesis LLM *(optional)* | 3B–4B instruct (`Q4_K_M`, Ollama) | 4-bit quantized | ~2.2–3.0 GB | Fits alongside unloaded/small NLP; unload NLP during heavy synthesis or use cloud API |

*Operational rule:* Ingestion/embedding batch jobs (`gpu-worker`) run sequentially and free CUDA cache (`torch.cuda.empty_cache()`) when idle so a local 3B–4B synthesis model stays safely under ~5.2 GB peak VRAM (leaving headroom for Windows/Linux desktop compositor on a laptop GPU).

## Consequences

- **Positive:** Every file in `company/`, `docs/`, and `AGENTS.md` aligns on the real showcase goal; Python `3.13` removes ML wheel pain; `timescale/timescaledb-ha:pg16` gives reliable TimescaleDB + `pgvector`; LangGraph + `PostgresSaver` delivers genuine auditable multi-agent engineering; VRAM budget is realistic for a 6 GB card.
- **Expected drift until M0–M5 complete:** `main` currently pins Python `>=3.14,<3.15`, mounts legacy `recommender`/`hitl` routers, depends on `astraeus-rag` and `astraeus-agent-runtime` directly from `apps/api`, lacks `langgraph`, uses `timescale/timescaledb:2.15.0-pg16` in Compose files, lacks `pytest` full-suite + web jobs in CI, and omits `.env.prod` from `.gitignore`. All gaps are tracked in the milestone roadmap in `docs/architecture-overview.md`.
- **Reversibility:** Switching `LLMProvider` between Ollama, cloud API, and replay fixtures requires config only (`ASTRAEUS_LLM_PROVIDER`).

## References

- `company/decisions/2026-12-29-resume-flagship-architecture.md`
- `docs/adr/0001-web-tooling-and-jose-jwt.md`
- `docs/adr/0002-cvxpy-constraint-stress-studio-pivot.md` (superseded)
- `docs/strategic-evolution-baseline.md` (2026-12-05 defect audit, historical)
