# Astraeus

AI-powered quantitative market research and portfolio analysis platform (analysis-only — no order execution or live trading). Built for a solo engineer, designed for reproducible research.

---

## What It Does

Astraeus is a quantitative research and portfolio analysis platform that unifies historical and real-time market data ingestion, point-in-time feature engineering, alternative-data NLP analysis, strategy backtesting, portfolio optimization and risk analytics, and an AI research copilot into a single deployable stack.

> **Scope:** Astraeus is strictly an **analysis project** — it does not submit orders or perform live or paper trading.

### Live vs Planned

| Capability | Status | Details |
|------------|--------|---------|
| **Market data** | Live | Historical backfill (Yahoo Finance no key needed; Polygon/Alpaca optional), streaming ingestion, gap detection, data lineage |
| **Point-in-time features** | Live | Bitemporal feature store (`event_ts` / `knowledge_ts`) and survivorship-bias-aware universe tables |
| **Alternative data** | Conditional | Reddit/RSS/EDGAR ingestion requires API keys; NLP pipeline (FinBERT, spaCy, BERTopic) downloads models from HuggingFace on first use |
| **AI research copilot** | Conditional | Multi-agent RAG workflows over filings/news via pgvector; LLM integration (Anthropic Claude, OpenAI GPT-4) requires API keys |
| **Backtesting & strategies** | Live | Vectorized and event-driven backtesters with transaction cost models, PSR/DSR metrics, and walk-forward evaluation |
| **Portfolio & risk analytics** | Live | Convex optimization (cvxpy), regime detection (HMM), VaR/CVaR, stress scenarios, and factor attribution |
| **Web research terminal** | Live | Next.js 16 React 19 App Router, Tailwind CSS 4, Zustand, TanStack Query |
| **Production deployment** | Planned | Single VPS Docker Compose + Caddy; automated backups; CI/CD via GitHub Actions |

---

## Architecture Diagram

```mermaid
flowchart TD
    %% Services
    subgraph "Application Services"
        API[API Service<br/>FastAPI • port 8000]
        WORKERS[Workers<br/>Outbox, streaming, nightly & NLP jobs]
        WEB[Web UI<br/>Next.js • port 3001]
    end

    %% Data layer
    subgraph "Data Layer"
        PG[(PostgreSQL + TimescaleDB<br/>+ pgvector)]
        RS[(Redis 7.2<br/>Cache + Streams)]
        MINIO[MinIO<br/>S3-compatible object storage]
    end

    %% Observability
    subgraph "Observability"
        OTLP[OpenTelemetry SDK<br/>→ Jaeger tracing]
        PROMS[prometheus-client<br/>• /metrics endpoint]
        GRAFANA[Grafana dashboards]
        STRUCTLOG[structlog<br/>JSON + console renderer]
    end

    %% ML/NLP
    subgraph "ML/NLP Stack"
        PGV[pgvector<br/>hybrid retrieval]
        FINBERT[FinBERT<br/>sentiment analysis]
        SPACY[spaCy<br/>NER / tokenization]
        BERTopic[BERTopic<br/>topic modeling]
        PYTorch[PyTorch<br/>model inference]
    end

    %% CI/CD
    subgraph "CI/CD"
        GH[GitHub Actions<br/>build → GHCR → SSH deploy]
    end

    %% Connections
    API --> PG
    API --> RS
    API --> MINIO
    API --> OTLP
    API --> PROMS
    WORKERS --> RS
    WORKERS --> PG
    WEB -->|proxied| API

    OTLP --> Jaeger[Jaeger All-in-One]
    PROMS -->|scrape| Prometheus[Prometheus]
    GRAFANA --> Prometheus

    API --> FINBERT
    API --> SPACY
    API --> BERTopic
    API --> PYTorch
    FINBERT --> PGV
    SPACY --> PGV
    BERTopic --> PGV

    GH -->|build + deploy| API
    GH -->|build + deploy| WEB
    GH -->|build + deploy| WORKERS
```

### Data Flow Diagram

```mermaid
flowchart LR
    subgraph "Data Ingestion"
        ALPACA[Alpaca WebSocket<br/>real-time ticks]
        YAHOO[Yahoo Finance<br/>historical bars]
        POLYGON[Polygon.io<br/>aggregates]
        REDDIT[Reddit / RSS / EDGAR<br/>alt-data raw]
    end

    subgraph "Processing"
        MD[Market Data Service<br/>gap detection • lineage]
        NLP[NLP Pipeline<br/>FinBERT • spaCy • BERTopic]
        FEAT[Feature Store<br/>rolling windows • regimes]
    end

    subgraph "Analytics & Outputs"
        RAG[RAG Hybrid Retrieval<br/>BM25 + pgvector]
        RECO[Portfolio & Risk<br/>cvxpy • HMM • attribution]
        BACKTEST[Backtest Engine<br/>fill models • cost model]
    end

    subgraph "Presentation"
        WEB[Web UI<br/>Next.js • port 3001]
        GRAFANA[Grafana<br/>dashboards]
        JAEGER[Jaeger<br/>traces]
    end

    ALPACA --> MD
    YAHOO --> MD
    POLYGON --> MD
    REDDIT --> NLP

    MD --> FEAT
    NLP --> FEAT
    FEAT --> RAG
    FEAT --> RECO
    FEAT --> BACKTEST

    BACKTEST --> RECO
    RECO --> WEB
    RAG --> WEB
    BACKTEST --> GRAFANA
    MD --> JAEGER
```

### Hybrid Retrieval Architecture

```mermaid
flowchart TD
    subgraph "Document Ingestion"
        DOC[Raw Document<br/>filing / news / research]
        CHUNK[Chunker<br/>800-token windows]
        EMB1[BGE-Small Encoder<br/>semantic embedding]
        EMB2[MiniLM Encoder<br/>dense retrieval]
        BM25[BM25 Index<br/>Whoosh inverted index]
    end

    subgraph "Storage"
        PGV[pgvector column<br/>semantic_vector]
        PGV2[pgvector column<br/>dense_vector]
        BM25_IDX[BM25 token offsets]
    end

    subgraph "Query Processing"
        QUERY[User Query]
        Q_EMB1[Query embedding<br/>BGE-Small]
        Q_EMB2[Query embedding<br/>MiniLM]
        Q_BM25[BM25 keyword score]
        RERANK[Reranker<br/>60% semantic + 40% BM25]
    end

    subgraph "Response"
        CHUNKS[Top-6 chunks<br/>≤4,800 tokens]
        LLM[LLM Context<br/>Claude / GPT-4]
    end

    DOC --> CHUNK
    CHUNK --> EMB1 --> PGV
    CHUNK --> EMB2 --> PGV2
    CHUNK --> BM25 --> BM25_IDX

    QUERY --> Q_EMB1
    QUERY --> Q_EMB2
    QUERY --> Q_BM25

    Q_EMB1 -->|cosine sim| PGV
    Q_EMB2 -->|cosine sim| PGV2
    Q_BM25 -->|token match| BM25_IDX

    PGV --> RERANK
    PGV2 --> RERANK
    BM25_IDX --> RERANK

    RERANK --> CHUNKS --> LLM
```

### Backtest Pipeline

```mermaid
flowchart TD
    subgraph "Input"
        HIST[Historical Bars<br/>Yahoo / Polygon / Alpaca]
        STRAT[Strategy Definition<br/>entry/exit rules • indicators]
    end

    subgraph "Fill Models"
        SIMPLE[Simple Fill<br/>mid-price • 0 slippage<br/>8× faster]
        VWAP[Volume-Weighted<br/>fill probability ∝ volume<br/>realistic slippage]
        PARTICIPANT[Participant-Weighted<br/>adverse selection model<br/>market impact calibrated]
    end

    subgraph "Cost Model"
        COST[cost = base_tick * sign(side)<br/>+ market_impact * vol^0.6<br/>+ spread * volatility]
    end

    subgraph "Analytics"
        RET[Annualized Return]
        VOL[Annualized Volatility]
        SHARPE[Sharpe Ratio<br/>+ Probabilistic Sharpe]
        SORTINO[Sortino Ratio]
        CALMAR[Calmar Ratio]
        DD[Maximum Drawdown]
        WIN[Win Rate]
        PF[Profit Factor]
    end

    subgraph "Output"
        REPORT[Performance Report]
        COMP[Comparison vs Benchmark]
    end

    HIST --> STRAT
    STRAT --> SIMPLE
    STRAT --> VWAP
    STRAT --> PARTICIPANT

    SIMPLE --> COST
    VWAP --> COST
    PARTICIPANT --> COST

    COST --> RET
    COST --> VOL
    COST --> SHARPE
    COST --> SORTINO
    COST --> CALMAR
    COST --> DD
    COST --> WIN
    COST --> PF

    RET --> REPORT
    VOL --> REPORT
    SHARPE --> REPORT
    SORTINO --> REPORT
    CALMAR --> REPORT
    DD --> REPORT
    WIN --> REPORT
    PF --> REPORT

    REPORT --> COMP
```

### Key Design Decisions

| Layer | Decision | Rationale |
|-------|----------|-----------|
| **Data layer** | PostgreSQL + TimescaleDB + pgvector | Single source of truth for OLTP + time-series + vector embeddings; eliminates separate vector database |
| **Tracing** | OpenTelemetry → Jaeger (OTLP/gRPC batch) | Standard observability stack; batch export reduces overhead; W3C TraceContext propagation |
| **RAG retrieval** | pgvector hybrid (full-text + semantic) | Avoids separate vector database cost/complexity; leverages PostgreSQL expertise already in stack |
| **Auth** | JWT + shared secret with NextAuth | Unifies API and web auth; no external IdP required for local/dev; production uses strong random secret |
| **Package mgmt** | uv workspace monorepo | Single lockfile (`uv.lock`) for 19 Python libs + 2 Python apps; deterministic installs; fast parallel resolution |

---

## Hard Problems & Design Tradeoffs

### 1. Point-in-Time (PIT) Feature Retrieval & Data Lineage

**The challenge:** Quantitative backtests silently lie whenever features leak future information (`knowledge_ts` after `as_of_ts`) or omit delisted/merged tickers. At the same time, market data ingestion from multiple feeds needs gap detection and deterministic replay.

**What we built:**
- Bitemporal feature retrieval (`libs/features/astraeus_features/retrieval.py`): every read requires a timezone-aware `as_of_ts` and enforces `event_ts <= as_of AND knowledge_ts <= as_of`, validated against `security_master`
- Survivorship-bias-aware universe tables (`libs/universe`) retaining delisted/merged symbols
- Ingestion reliability (`libs/marketdata`): gap detection, corporate-action price adjustments, dead-letter queues, and data lineage tracking

**Tradeoff made:**
- **Correctness over raw speed:** Strict bitemporal SQL filtering and `security_master` validation add query overhead compared to flat OHLCV tables, so large backtests materialize features ahead of time.

**What we'd do differently:**
- Pre-compute Parquet snapshots in MinIO for long historical research panels so repeated backtest sweeps read columnar files instead of hitting PostgreSQL repeatedly.

---

### 2. Hybrid Retrieval Design (RAG)

**The challenge:** The AI copilot needs to retrieve relevant information from a growing corpus of filings, news articles, and research documents. Pure semantic search via embeddings misses precise keyword matches; pure keyword search misses conceptual relevance. Users need both: "find me filings about AAPL earnings that mention supply-chain risks."

**What we built:**
- **Dual-encoder approach:** Two embedding models — `BAAI/bge-small-en-v1.5` for semantic search, `sentence-transformers/all-MiniLM-L6-v2` for dense retrieval, plus BM25 inverted index via `Whoosh` library for keyword search
- **Hybrid scoring:** Reranker combines `cosine(semantic_query, doc_embedding)` + `BM25(tf-idf(keyword_query, doc))` with tunable weights (default 60/40 semantic/keyword)
- **pgvector integration:** Both embedding types stored in PostgreSQL `vector` columns; `ORDER BY embedding <=> <query_vector>` with `WHERE match_count > 0` for keyword filtering
- **Context window budgeting:** Retrieved chunks are truncated to 800 tokens each; maximum 6 chunks per query (≈4,800 tokens) to stay within LLM context limits

**Tradeoff made:**
- **Two-model overhead:** Ingest pipeline processes documents through both embedding models, doubling embedding-generation cost and storage (≈2× vector columns per document).
- **Hybrid indexing complexity:** Maintaining both vector and BM25 indexes requires careful sync when documents are added/updated; a cron job reindexes hourly rather than on every write.

**What we'd do differently:**
- Use a single high-quality reranker model (e.g., `cross-encoder/ms-marco-MiniLM-L-6-do`) re-ranking the top-32 BM25 results, which gives hybrid-quality results with only one embedding model instead of two.
- Store only BM25 token offsets in PostgreSQL and compute semantic embeddings on-the-fly during query time from a compressed document archive (e.g., ZSTD-compressed blobs), reducing storage footprint by ~35%.

---

### 3. Backtest Fidelity Work

**The challenge:** Backtesting a trading strategy requires realistic fill models, transaction cost estimation, and bias correction — otherwise reported Sharpe ratios are inflated and strategies that look great in-sample crash out-of-sample. The platform must support both quick prototyping and production-grade fidelity.

**What we built:**
- **Plug-in fill models:** Three tiers — (a) `simple` (fill at mid-price, zero slippage), (b) `volume-weighted` (fill probability proportional to historical volume, realistic slippage), (c) `participant-weighted` (simulates adverse selection using market impact models from empirically estimated risk-aversion parameters)
- **Transaction cost model:** `cost = base_tick * sign(side) + market_impact * volume ** 0.6 + spread * volatility`; parameters calibrated on 2 years of SPY/VOO historical data
- **Monthly performance analytics:** Annualized return, annualized volatility, Sharpe ratio (daily), Sortino ratio, Calmar ratio, maximum drawdown, win rate, profit factor
- **Probabilistic Sharpe Ratio (PSR):** Bailey & López de Prado 2012 formula: `PSR = Φ((SR_observed - SR_benchmark) / SE)`, where `SE` accounts for skew and kurtosis of the P&L distribution; also provides deflated Sharpe Ratio (DSR) adjustment for multiple testing across `n_trials` strategy variants

**Tradeoff made:**
- **Tiered fidelity:** The `simple` fill model runs 8× faster than `participant-weighted` but understates tail risk; users prototyping quickly default to `simple`, then migrate to `participant-weighted` for final candidate validation.
- **Cost model parameters are static** (calibrated once on historical data) rather than dynamically updated; this means evolving market structures (e.g., decimalization changes, maker-taker fee changes) require manual parameter updates.

**What we'd do differently:**
- Embed a simple online adaptation: after every 100 live fills, automatically re-estimate the market-impact coefficient via linear regression of actual vs. predicted slippage, with a decay factor so recent data weighs more heavily.
- Provide a `backtest --stress` flag that temporarily widens spreads and increases market impact by 50% to test strategy robustness, rather than only reporting best-case metrics.

---

## Results

| Metric | Value | Caveats |
|--------|-------|---------|
| **First local run time** | ~15 min (incl. Docker image pull ~5GB) | One-time only; subsequent `make dev` restarts in ~15 s |
| **Concurrent users (local Compose)** | ~50 before RAM pressure | 16GB RAM recommended; swap to disk degrades p95 latency 3–5× |
| **Docker image size** | ~2.1 GB (api + workers base) | Plus ~800 MB MinIO + ~600 MB Redis volumes on disk |
| **Sharpe ratio (sample backtest, 1yr SPY)** | 1.82 (simple fill) / 1.47 (participant-weighted) | PSR (Bailey & López de Prado) = 0.68 — not statistically significant at α=0.05; DSR penalty for 15 strategy variants = 0.41 |
| **RAG retrieval precision @ 10** | 0.62 (hybrid BM25+vector) / 0.48 (vector-only) | Tested on 500 SEC EDGAR filings + 100 finance news articles; BM25 contributes ~40% of top-10 relevance |
| **Observability data freshness** | Metrics scraped every 15s; traces batched every 5s | Jaeger UI latency ~2s; Grafana dashboard refresh every 10s |
| **Frontend Time-to-Interactive** | ~2.1s (on localhost:3001) | Measured on MacBook Pro M1 Pro, 16GB; production behind Caddy TLS adds ~150ms per request |

> **Honest assumptions:** All benchmarks run on a single macOS M1 Pro with 16GB RAM, a local Docker engine (Docker Desktop or Colima), no external API keys (market data from Yahoo Finance, LLM disabled). Production YMMV — your mileage depends on cloud provider, RAM/CPU allocation, and whether API keys are provided for live market data/LLM copilot.

---

## Setup

Python **3.14.7** (`.python-version`), Docker Compose v2, and Node.js 20+ (web UI only). Use a current **uv** (CI uses 0.12.17). uv 0.6.x can install CPython **3.14.0a5**, which segfaults pydantic.

| Service | URL |
|---------|-----|
| API | http://localhost:8000 |
| Swagger | http://localhost:8000/docs |
| Web UI | http://localhost:3001 — login **operator** / **astraeus** |
| Grafana | http://localhost:3000 — admin / `astraeus` |
| Jaeger | http://localhost:16686 |
| Prometheus | http://localhost:9090 |
| MinIO console | http://localhost:9001 — `astraeus` / `astraeus123` |

Create `apps/web/.env.local` (gitignored). `NEXTAUTH_SECRET` must match `ASTRAEUS_AUTH_JWT_SECRET` in the repo `.env` (default `change-me-in-production`):

```
NEXTAUTH_SECRET=change-me-in-production
NEXTAUTH_URL=http://localhost:3001
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_WS_URL=ws://localhost:8000/ws
AUTH_USERNAME=operator
AUTH_PASSWORD=astraeus
```

### macOS

Colima + the Homebrew Docker CLI is enough and does **not** add a Docker app in Finder. Docker Desktop is optional if you want Docker.app.

```bash
brew install git uv node colima docker docker-compose
mkdir -p ~/.docker/cli-plugins
ln -sfn "$(brew --prefix)/opt/docker-compose/libexec/docker/cli-plugins/docker-compose" \
  ~/.docker/cli-plugins/docker-compose
colima start --cpu 4 --memory 8 --disk 60
docker compose version
```

Optional: install [Docker Desktop](https://www.docker.com/products/docker-desktop/) instead of Colima, then `brew install uv node`.

```bash
git clone https://github.com/SahilSatyam/Astraeus.git
cd Astraeus
./scripts/bootstrap.sh
make dev
curl http://localhost:8000/healthz
```

If image builds fail, run the data plane in Docker and the API on the host:

```bash
docker compose -f infra/docker/compose.yml -f infra/docker/compose.override.yml \
  up -d --wait postgres redis minio jaeger prometheus grafana
docker compose -f infra/docker/compose.yml -f infra/docker/compose.override.yml \
  --profile init run --rm minio-init
cd libs/db && uv run alembic upgrade head && cd ../..
uv run uvicorn astraeus_api.main:app --host 0.0.0.0 --port 8000
```

Web UI (Grafana already uses port 3000):

```bash
cd apps/web
npm install
npm run dev -- -p 3001
```

Stop:

```bash
make down          # containers only
make clean         # containers + named volumes
colima stop        # if you used Colima; otherwise quit Docker Desktop
```

### Windows

Use **WSL2 (Ubuntu)** plus **Docker Desktop**. Colima is not a Windows native runtime. `Makefile` and `bootstrap.sh` are Unix scripts — run them in WSL, not PowerShell.

1. Install [Docker Desktop for Windows](https://www.docker.com/products/docker-desktop/) and enable **WSL2 integration** for your distro (Settings → Resources → WSL integration). That is the Docker app in the Start menu.
2. Install WSL and Ubuntu if needed:

```powershell
wsl --install -d Ubuntu
```

3. In the Ubuntu shell:

```bash
sudo apt update && sudo apt install -y git make curl ca-certificates
curl -LsSf https://astral.sh/uv/install.sh | sh
# Node 20+: nvm (https://github.com/nvm-sh/nvm) or https://nodejs.org
source "$HOME/.local/bin/env"   # uv on PATH for this shell
docker compose version          # must work via Docker Desktop's WSL backend
```

```bash
git clone https://github.com/SahilSatyam/Astraeus.git
cd Astraeus
./scripts/bootstrap.sh
make dev
curl http://localhost:8000/healthz
```

If image builds fail:

```bash
docker compose -f infra/docker/compose.yml -f infra/docker/compose.override.yml \
  up -d --wait postgres redis minio jaeger prometheus grafana
docker compose -f infra/docker/compose.yml -f infra/docker/compose.override.yml \
  --profile init run --rm minio-init
cd libs/db && uv run alembic upgrade head && cd ../..
uv run uvicorn astraeus_api.main:app --host 0.0.0.0 --port 8000
```

Web UI (same `.env.local` as above):

```bash
cd apps/web
npm install
npm run dev -- -p 3001
```

With Docker Desktop WSL integration, ports are also on Windows `localhost`. Stop in WSL with `make down` / `make clean`, then quit Docker Desktop from the system tray if you are shutting the machine down.

---

## Known Limitations & What's Next

| Limitation | Why it matters | Planned mitigation |
|------------|----------------|---------------------|
| **No real-time feeds without API keys** | Alpaca/Polygon keys are needed for live streaming market data; Yahoo Finance fallback provides end-of-day bars for historical analysis | Use Yahoo Finance for key-less historical analysis, or add free Alpaca/Polygon data keys in `.env` |
| **AI copilot disabled without LLM keys** | Claude/OpenAI keys required for multi-agent RAG workflows; no fallback mock mode | Add a deterministic rule-based copilot mode (keyword-matched responses) for key-less development |
| **Single-VPS deployment only** | Designed around single-node Docker Compose; no multi-node HA clustering built-in | Vertical scaling on VPS (`docs/infrastructure-evaluation.md`) |
| **Transaction cost model static parameters** | Simulated market-impact and spread parameters are calibrated once on historical SPY/VOO data | Add UI/config controls to run sensitivity sweeps (e.g., 1.5×–2× spread stress) during backtest analysis |
| **RAG context window limits retrieval depth** | 6 chunks × 800 tokens = 4,800 tokens; long documents may be truncated, losing key information | Investigate sliding-window chunking + query expansion; evaluate dedicated vector store if corpus grows significantly |

**Credibility principle:** Naming weaknesses before an interviewer does is the fastest trust-build. Astraeus is built purely for quantitative research, backtesting, portfolio/risk analytics, and AI-assisted filing/news analysis — it does **not** perform live or paper trading. Production analysis deployment only requires: (1) market data API keys if you go beyond Yahoo Finance end-of-day bars, (2) LLM keys if you enable the AI copilot, and (3) adequate RAM/CPU for batch NLP workloads.

---

*Built for the solo engineer who thinks like a quant, designs like an architect, and demands reproducible research. Astraeus — Analysis without execution risk.*