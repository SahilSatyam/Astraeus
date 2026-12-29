# Data Flow

Status tags are defined in [architecture-overview.md](architecture-overview.md). Astraeus has **five core flows** spanning all three showcase pillars plus the evaluator demo path.

## Flow 1 — PIT Market Data Ingestion `(Current + M1 fixes)`

```mermaid
flowchart LR
    Src["Yahoo Finance (default)\nPolygon / Alpaca / FRED (optional)"] --> AD["libs/marketdata adapters"]
    AD --> ING["run_ingestion (SHA-256 hash)"]
    ING --> LIN[("data_lineage")]
    ING -->|"validation error"| DLQ[("DLQ")]
    ING --> RAW[("market_bars_raw")]
    RAW --> ADJ["adjustments.py\n(geometric split+div + vwap, M1)"]
    ADJ --> BAR[("market_bars_adjusted")]
    ING --> GAP["exchange_calendars gap check"]
    GAP --> GAPS[("data_gaps")]
```

All rows carry `event_ts` and `knowledge_ts` (`UTC TIMESTAMPTZ`, `INV-2`).

## Flow 2 — Classical Quant: Portfolio, Backtest & Regime `(Planned — M1, M2)`

```mermaid
sequenceDiagram
    participant U as Analyst Browser
    participant W as Next.js BFF Proxy
    participant A as FastAPI (CPU-only)
    participant T as asyncio.to_thread
    participant D as PostgreSQL
    U->>W: "POST /api/proxy/portfolio/optimize (or /backtests/run, /regime/fit)"
    W->>A: "Forward with HS256 JWT <= 300 s"
    A->>D: "Read AdjustedBar + universe where knowledge_ts <= as_of"
    A->>T: "cvxpy solve (3 s limit, 8 s timeout) / backtest / HMM"
    T-->>A: "Result + raw status + duals (or NAV ledger / posteriors)"
    A->>D: "Persist OptimizationRun / BacktestRun / RegimeSnapshot"
    A-->>W: "Typed response or RFC 7807 problem+json"
```

Non-optimal `cvxpy` statuses return verbatim with **no weights** (`INV-5`).

## Flow 3 — GPU NLP & Bitemporal Hybrid RAG Indexing `(Planned — M3)`

Runs inside **`gpu-worker` (Compose profile `gpu`)** on the **RTX 4050 (6 GB VRAM)** using FP16 sequential batching so `apps/api` remains slim and CPU-only (`AD-9`):

```mermaid
flowchart LR
    EDG["SEC EDGAR 10-K / 10-Q / 8-K\n(real acceptance timestamp)"] --> CLN["Clean + chunk (token-aware)\npreserve knowledge_ts"]
    CLN --> NER["spaCy NER + entity linker (CPU)"]
    CLN --> FIN["FinBERT sentiment (GPU FP16 ~0.45 GB)"]
    CLN --> EMB["bge-base-en-v1.5 768-d (GPU FP16 ~0.25 GB)"]
    NER --> PG[("PostgreSQL\nTimescaleDB + pgvector")]
    FIN --> PG
    EMB -->|"HNSW + GIN FTS"| PG
```

Query path (hybrid retrieval with PIT enforcement):
1. Filter `document_chunk` where `knowledge_ts <= as_of` and ticker matches (`INV-2`).
2. Run **BM25 / Postgres FTS** (`GIN`) + **dense cosine** (`pgvector` HNSW) with fixed `doc_id`→`chunk_id` join.
3. Fuse top-K candidates via **Reciprocal Rank Fusion (RRF)**.
4. Optionally rerank top-20 → top-5 with `BAAI/bge-reranker-base` (GPU worker / lazy cache, graceful degradation when GPU profile is offline).
5. Return ranked chunks with exact `chunk_id`, filing accession number, `knowledge_ts`, and quote span.

## Flow 4 — Bounded LangGraph Multi-Agent Research Run `(Planned — M4)`

```mermaid
flowchart TD
    Q["Research Query + as_of + Holdings ID"] --> P["Planner Node"]
    P -->|"deterministic args"| QT["Quant Tool Node\n(portfolio, stress, VaR, backtest, regime)"]
    P -->|"PIT query"| RT["RAG Evidence Tool Node\n(hybrid BM25 + pgvector + RRF)"]
    QT -->|"persisted run_ids"| SYN["Synthesizer Node\n(LLMProvider: Ollama / API / Replay)"]
    RT -->|"<untrusted_data> XML sandboxed chunks"| SYN
    SYN --> VER{"Verifier Node\n(INV-8 citations + math refs)"}
    VER -->|"pass"| DONE["completed (persisted brief + traces)"]
    VER -->|"uncited claim, retries left"| SYN
    VER -->|"no evidence / infeasible / budget hit"| REF["refused / budget_exceeded"]
    P -.->|"PostgresSaver checkpoint every edge"| PG[("PostgreSQL")]
    QT -.-> PG
    RT -.-> PG
    SYN -.-> PG
    VER -.-> PG
```

- **Prompt-injection guard:** Filing/news text is wrapped in `<untrusted_data>` XML delimiters before entering prompts; tool execution never takes raw instructions from retrieved text.
- **Cost & step budget:** Tracked per node in Postgres; exceeding cap exits cleanly to `budget_exceeded`.
- **Zero-GPU/Zero-key CI & Demo:** `ASTRAEUS_LLM_PROVIDER=replay` runs the exact same graph against deterministic recorded fixtures.

## Flow 5 — `READ_ONLY_DEMO` Evaluator Flow `(Current guard + M5 seed)`

- `ReadOnlyDemoMiddleware` blocks non-health `POST`/`PUT`/`PATCH`/`DELETE` with `403` (`astraeus.api.read_only_demo`).
- Anonymous `GET`/`HEAD` resolve as `Role.VIEWER`.
- Evaluators browse **pre-seeded, persisted PostgreSQL artifacts** from Flows 1–4: Data Health, `cvxpy` optimization & stress tearsheets, backtest/regime runs, RAG retrieval traces with citations, and full LangGraph step-by-step transcripts. Zero live LLM spend, zero DB mutation risk.
