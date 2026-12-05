# System Components

## Application Services

### 1. API Service (`apps/api`)

**Purpose:** Primary HTTP interface for the platform. Serves CRUD operations, AI copilot, recommendations, market data queries, and health probes.

**Responsibilities:**
- Request routing and validation
- Authentication and authorization enforcement
- Rate limiting (per-route, Redis-backed)
- Observability instrumentation (traces, metrics, structured logs)
- OpenAPI schema generation

**Dependencies:**
- PostgreSQL (via `astraeus-db`)
- Redis (rate limiting, caching)
- MinIO (document storage for RAG)
- All `libs/*` packages

**Public Interfaces:**
- `GET /healthz` — Liveness probe
- `GET /readyz` — Readiness probe (checks DB connectivity)
- `GET /version` — Service metadata
- `GET /metrics` — Prometheus scrape endpoint
- `POST /agents/runs` — Start AI workflow
- `GET /agents/runs/{id}` — Get workflow status
- `GET /agents/runs/{id}/trace` — Get workflow trace
- Market data, features, alt-data, RAG, recommender, HITL routes

**Internal Workflow:**
```mermaid
flowchart TD
    A[Incoming Request] --> B[ProxyHeadersMiddleware]
    B --> C[RequestContextMiddleware]
    C --> D[RateLimitMiddleware]
    D --> E[FastAPI Router]
    E --> F[Auth Dependency]
    F --> G[Business Logic]
    G --> H[Database/Cache]
    H --> I[Response Serialization]
```

**Error Handling:** Centralized exception handlers convert `AstraeusError` to RFC 7807 Problem Details JSON. Unhandled exceptions return 500 with a correlation request_id.

**Scalability:** Stateless — can run multiple replicas behind Caddy. Rate limiting state shared via Redis.

**Failure Modes:**
- DB unavailable → `/readyz` returns 503, liveness still OK
- Redis unavailable → Rate limiter falls back to in-memory (per-process)
- MinIO unavailable → RAG/document endpoints degrade gracefully

---

### 2. Workers Service (`apps/workers`)

**Purpose:** Background task execution — streaming ingestion, outbox relay, nightly batch jobs.

**Responsibilities:**
- Outbox relay: Drains outbox table into Redis Streams (every 2 seconds)
- Gap detection: Compares exchange calendar vs actual data (nightly)
- Corporate action adjustment: Rebuilds adjusted price bars (nightly)
- Streaming ingestion: WebSocket connection for live market bars (continuous)

**Dependencies:**
- PostgreSQL (market data tables, outbox)
- Redis Streams (event publishing)
- Alpaca WebSocket API (streaming)

**Internal Workflow:**
```mermaid
flowchart TD
    A[Worker Startup] --> B[Configure Logging + Tracing]
    B --> C[Create Session Factory]
    C --> D[Create Stream Publisher]
    D --> E[Launch Tasks]
    E --> F[Outbox Relay Task]
    E --> G[Nightly Scheduler Task]
    E --> H[Streaming Worker Task]
    F --> I[Loop: SELECT unpublished → XADD → UPDATE]
    G --> J[Loop: Gap Detection → Adjustment Rebuild]
    H --> K[WebSocket → Parse → INSERT bars]
    L[SIGINT/SIGTERM] --> M[Stop Event Set]
    M --> N[Cancel All Tasks]
    N --> O[Graceful Shutdown]
```

**Error Handling:** Each task runs independently with its own error handling. Streaming worker auto-restarts with 10-second backoff on failure.

**Scalability:** Single instance (outbox relay requires single-writer semantics). Streaming can be sharded by symbol.

**Failure Modes:**
- Redis unavailable → Outbox relay logs events (no publish), retries on reconnect
- Alpaca WS disconnect → Auto-reconnect with exponential backoff
- Nightly job failure → Logged, retried next cycle

---

### 3. Web Frontend (`apps/web`)

**Purpose:** Next.js 16 single-page application providing the quantitative research and portfolio analysis UI.

**Responsibilities:**
- Portfolio analytics, exposures, and factor attribution dashboards
- Strategy backtest comparison and optimization views
- Market data charts (ECharts, Lightweight Charts)
- AI research copilot chat interface
- Analytical recommendation review

**Dependencies:**
- API Service (REST + WebSocket)
- NextAuth 4 (authentication)

**Technology:**
- Next.js 16 (App Router, SSR)
- React 19
- Tailwind CSS 4
- TanStack Query (data fetching)
- TanStack Table (data grids)
- Zustand (client state)
- Zod (validation)
- ECharts + Lightweight Charts (visualization)

---

## Shared Libraries

```mermaid
graph TD
    subgraph Core
        domain[astraeus-domain]
        contracts[astraeus-contracts]
        config[astraeus-config]
        db[astraeus-db]
        observability[astraeus-observability]
        auth[astraeus-auth]
        entities[astraeus-entities]
    end

    subgraph Market Data
        marketdata[astraeus-marketdata]
        universe[astraeus-universe]
        features[astraeus-features]
    end

    subgraph Intelligence
        nlp[astraeus-nlp]
        altdata[astraeus-altdata]
        rag[astraeus-rag]
        agent_runtime[astraeus-agent-runtime]
        recommender[astraeus-recommender]
    end

    subgraph Quant
        portfolio[astraeus-portfolio]
        strategy[astraeus-strategy]
        regime[astraeus-regime]
        ensemble[astraeus-ensemble]
    end

    config --> domain
    db --> config
    observability --> config
    auth --> config
    marketdata --> db
    marketdata --> contracts
    features --> db
    nlp --> db
    altdata --> nlp
    rag --> db
    agent_runtime --> rag
    recommender --> features
    portfolio --> features
    strategy --> portfolio
    regime --> features
    ensemble --> strategy
```

### Library Catalog

| Library | Purpose | Key Exports |
|---------|---------|-------------|
| `astraeus-domain` | Pure domain types, no IO | `Symbol`, `StrategyId`, `RunId`, `AstraeusError` |
| `astraeus-contracts` | Shared DTOs and event schemas | `BarEvent`, `HealthResponse`, `PortfolioWeight`, `SignalEvent` |
| `astraeus-config` | Centralized pydantic-settings | `Settings`, `DatabaseSettings`, `RedisSettings`, `Environment` |
| `astraeus-db` | SQLAlchemy models + Alembic migrations | `Base`, `get_engine`, `get_sessionmaker`, `dispose_engines` |
| `astraeus-observability` | Logging, tracing, metrics | `configure_logging`, `configure_tracing`, `Redactor` |
| `astraeus-auth` | JWT validation + RBAC | `Principal`, `Role`, `get_current_user`, `require_role` |
| `astraeus-marketdata` | Market data ingestion + streaming | Adapters, gap detection, adjustments, outbox relay |
| `astraeus-universe` | Asset universe management | Bitemporal membership tracking |
| `astraeus-features` | Feature store DSL | Registration, materialization, PIT retrieval |
| `astraeus-nlp` | NLP pipeline | Sentiment (FinBERT), NER (spaCy), embeddings, topics (BERTopic) |
| `astraeus-altdata` | Alternative data ingestion | Reddit, RSS, SEC EDGAR connectors |
| `astraeus-rag` | RAG retrieval | Hybrid BM25 + vector search with reciprocal rank fusion |
| `astraeus-agent-runtime` | AI agent framework | Workflow orchestrator, step execution, cost tracking |
| `astraeus-recommender` | ML recommendations | Analytical recommendation pipeline with explainability |
| `astraeus-portfolio` | Portfolio optimization & risk | Convex optimization (cvxpy), VaR/CVaR, stress tests, factor attribution |
| `astraeus-strategy` | Strategy research & backtesting | Strategy registry, fill/cost models, signal generation, PSR/DSR metrics |
| `astraeus-regime` | Market regime detection | Hidden Markov Models (hmmlearn) |
| `astraeus-ensemble` | Strategy ensemble | Multi-strategy combination logic |
| `astraeus-entities` | Business entities | Shared entity definitions |
