# System Components

Status tags are defined in [architecture-overview.md](architecture-overview.md). Reflects `main` (`b759c16`) and the target 3-pillar architecture in [ADR-0003](adr/0003-full-suite-quant-rag-langgraph-gpu.md).

## Applications

### `apps/api` — FastAPI CPU-Only Service `[Current / Live]`

- **Role:** HTTP interface for health, market data, features, and (as M1–M4 land) portfolio, backtests, regime, RAG search, and LangGraph agent runs.
- **Entrypoint:** `astraeus_api.main:app` (`create_app`).
- **Middleware (outermost first):** `ProxyHeadersMiddleware`, `ReadOnlyDemoMiddleware`, `RateLimitMiddleware`, `RequestContextMiddleware`.
- **Target fix `(Planned — M0)`:** Remove direct CUDA `torch` transitive dependency (`astraeus-nlp` / `astraeus-rag` GPU deps) so the `api` image stays `<= 800 MB` CPU-only (`AD-9`).
- **Prune `(Planned — M0)`:** Delete `routes/recommender.py` (`/reco`). Rebuild `routes/agents.py`, `routes/rag.py`, `routes/altdata.py`, and analytical `routes/hitl.py` across M3–M4.

### `apps/web` — Next.js 16 BFF & UI `[Current / Live]`

- **Current routes:** `/`, `/data-health`, `/login`, `/api/auth/[...nextauth]`, `/api/health`, `/api/proxy/[...path]` (HS256 JWT minting).
- **Planned showcase pages:** Portfolio & `cvxpy` Constraint/Stress Studio `(M1)`, Backtest & HMM Regime Lab `(M2)`, Hybrid RAG Filing Search & Eval Viewer `(M3)`, LangGraph Agent Run & Step-Trace Inspector `(M4)`.

### `apps/workers` & `gpu-worker` `[Current / needs split in M0, M3]`

- **`apps/workers` (CPU):** Market data seeding, corporate-action adjustment, gap detection, scheduled backfills (fixing broken imports & omitting `praw`/Alpaca key confusion).
- **`gpu-worker` `(Planned — M3)`:** Dedicated Compose profile (`gpu`) running Python `3.13` + CUDA PyTorch for **RTX 4050 (6 GB VRAM)** FP16 batch NLP (`ProsusAI/finbert`, canonical `BAAI/bge-base-en-v1.5` `768-d` embeddings, `BAAI/bge-reranker-base` reranker). Claims async work from PostgreSQL `gpu_jobs` (`SELECT ... FOR UPDATE SKIP LOCKED`) and serves internal-only query-time RPC (`/internal/embed`, `/internal/rerank`, `/healthz`) to `apps/api` (never published by Caddy).

## Libraries — Pillar 1: Classical Quantitative Finance (Full Suite)

| Package | Role & Current Defects to Fix | Milestone |
|---|---|---|
| `astraeus_marketdata` | `yahoo`, `polygon`, `alpaca`, `alphavantage`, `fred` adapters; SHA-256 lineage; DLQ; gap detection. *Fix:* geometric dividend adj & `vwap` scaling. | `M1` |
| `astraeus_universe` | Bitemporal security master & universe. *Fix:* `members()` delisted symbol leak across revisions; deduplicate `instruments`. | `M1` |
| `astraeus_features` | Feature registry & PIT retrieval. *Fix:* `feature_{group}_{name}` resolution, valid Postgres `as_of` SQL, read adjusted bars. | `M1` |
| `astraeus_portfolio` | **Core engine:** `mvo`, `black_litterman`, `cvar`, `risk_parity` (ERC/HRP), 8 constraints, Ledoit-Wolf/factor cov, hist/param/MC/t-copula VaR/CVaR, 4 stress scenarios, Brinson-Fachler, FF5+MOM OLS (Newey-West), PDF/report builders. *Fix:* zeroed `_estimate_asset_betas()`, VaR scale mismatch, disable `FallbackExecutor` (`INV-5`), add dual/shadow-price diagnostics, drop unused `celery` dep. | `M1` |
| `astraeus_strategy` | Vectorized & event-driven backtesting, strategies, PSR/DSR metrics. *Fix:* `Momentum12_1` returning `{}`, `on_bar()` returning `[]`, NAV-relative cost denominator, PSR/DSR `sqrt(252)` & kurtosis double-subtraction, walk-forward / purged CV. | `M2` |
| `astraeus_regime` | HMM regime detector. *Fix:* chronological observation sort, full-sequence inference using `transmat_`, sign-aligned state labeling. | `M2` |
| `astraeus_ensemble` | Signal combination. *Decision in M2:* wire deterministically into `strategy` comparisons or fold into `strategy`. | `M2` |

## Libraries — Pillar 2: GPU NLP & Bitemporal Hybrid RAG

| Package | Role & Current Defects to Fix | Milestone |
|---|---|---|
| `astraeus_entities` | Entity master & ticker/CIK aliasing. | `M3` |
| `astraeus_altdata` | SEC EDGAR filing ingestion (10-K/10-Q/8-K) & news. *Fix:* download full filing text (not 4 metadata headers!), preserve true SEC filing acceptance `knowledge_ts` (`INV-2`). | `M3` |
| `astraeus_nlp` | Cleaner, chunker, spaCy NER, FinBERT sentiment, `bge-base-en-v1.5` embeddings, `bge-reranker-base` reranker, `<untrusted_data>` XML prompt sandboxing. *Remove:* optional `topics` extra (BERTopic/UMAP/HDBSCAN). *Fix:* write `entity_mention` rows & run FP16 on RTX 4050. | `M3` |
| `astraeus_rag` | Hybrid BM25 (`GIN` FTS) + dense vector (`pgvector` HNSW) + RRF + cross-encoder rerank. *Fix:* `_bm25_search` `doc_id`→`chunk_id` join, wire active embedder, enforce `knowledge_ts <= as_of`, add reproducible Recall@k / MRR / faithfulness eval suite (`INV-9`). | `M3` |

## Libraries — Pillar 3: Bounded Multi-Agent Orchestration

| Package | Role & Current Defects to Fix | Milestone |
|---|---|---|
| `astraeus_agent_runtime` | **Target:** **LangGraph** state machine + **`PostgresSaver`** checkpointer (`AD-8`), `LLMProvider` (Ollama 3B–4B Q4_K_M / cloud API / replay fixtures), real deterministic quant & RAG tools (zero stubs!), step/cost caps, verifier node enforcing `INV-8`, analytical HITL interrupt. *Fix:* replace custom Python loop, delete 18 stub tools, fix `step_id` cost accounting, wire Postgres persistence. | `M4` |

## Shared Platform Libraries `[Current / Live]`

`astraeus_domain`, `astraeus_contracts` (`AD-6`), `astraeus_config`, `astraeus_auth`, `astraeus_db`, `astraeus_observability`.

## Pruned / Non-Goals `[Pruned / Removed]`

- `libs/recommender` + `apps/api/routes/recommender.py` (opaque buy/sell picks; violates `INV-1`).
- `BERTopic` / `UMAP` / `HDBSCAN` / `topic_refit.py`.
- `redis` and `minio` clients/services and `celery` dependency in `libs/portfolio`.
- Live/paper trading, OMS, brokers, kill-switches, reconciliation workers.
- Legacy unbacked placeholder web shells.

## Dependency Direction (Target)

```mermaid
flowchart TD
    WEB["apps/web"] -.->|"HTTP via /api/proxy/*"| API["apps/api (CPU-only)"]
    API --> PORT["portfolio"]
    API --> STRAT["strategy"]
    API --> REG["regime"]
    API --> MD["marketdata"]
    API --> FEAT["features"]
    API --> RAG["rag (SQL/pgvector query mode)"]
    API --> AGT["agent_runtime (LangGraph)"]
    AGT --> PORT
    AGT --> STRAT
    AGT --> RAG
    GPUW["gpu-worker (CUDA torch, RTX 4050)"] --> ALT["altdata"]
    GPUW --> NLP["nlp (FinBERT, BGE, reranker)"]
    GPUW --> RAG
    NLP --> ENT["entities"]
    FEAT --> UNI["universe"]
    MD --> DB["db"]
    UNI --> DB
    RAG --> DB
    AGT --> DB
    PORT --> DOM["domain"]
```

`scripts/import_audit.py` enforces import boundaries in CI (widened in M0 to guard against CUDA `torch` leaking into `apps/api` and any trading/broker imports).
