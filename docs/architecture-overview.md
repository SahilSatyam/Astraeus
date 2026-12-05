# Architecture Overview

## Executive Summary

Astraeus is an AI-powered quantitative market research and portfolio analysis platform. It combines historical and streaming market data ingestion, point-in-time feature engineering, NLP-driven alternative data analysis, strategy backtesting, portfolio optimization and risk analytics, and an AI research copilot into a single deployable stack.

> **Scope note (2026-12-05):** Astraeus is strictly an **analysis-only platform** — it does not submit orders or perform live/paper trading.

**Business Problem:** Provide a solo researcher or small team with institutional-grade quantitative research, backtesting, and portfolio risk analytics — at a fraction of the cost (~$30–87/month on a single VPS).

**Key Goals:**
- Historical and real-time market data ingestion with gap detection and lineage
- Point-in-time (PIT) feature engineering free of lookahead bias
- Strategy backtesting with realistic fill and transaction-cost models
- AI-assisted research theses and analytical recommendations (RAG + multi-agent)
- Portfolio optimization, regime detection, and risk analytics (VaR, CVaR, stress tests, factor attribution)
- Full observability and reproducibility

## Non-Functional Requirements

| Requirement | Target |
|-------------|--------|
| Scalability | ~500 concurrent users on single VPS (16GB RAM) |
| Availability | 99.5% uptime (single-node, graceful degradation) |
| Latency (API) | p95 < 250ms for CRUD, p95 < 2s for AI workflows |
| Data Freshness | Real-time streaming (sub-second), batch nightly |
| Security | JWT auth, RBAC, secrets validation, rate limiting |
| Observability | Structured logging, distributed tracing, metrics |
| Cost | ~$30–87/month on a single VPS (plus optional LLM/data API usage) |

## Architectural Principles

1. **Monorepo with workspace isolation** — All 19 Python libraries and 3 apps share a single lockfile and maintain strict import boundaries.
2. **Event-driven where it matters** — Outbox pattern for reliable event publishing; Redis Streams for inter-service communication.
3. **Fail-fast on misconfiguration** — Services refuse to boot in staging/prod with default development secrets.
4. **Point-in-time correctness** — All financial data uses bitemporal modeling (event_ts + knowledge_ts) to prevent lookahead bias.
5. **Defense in depth** — Rate limiting, JWT/RBAC enforcement, prompt-injection isolation, and output validation.
6. **Observability by default** — Every request gets a trace_id, request_id, and structured log context.

## Design Decisions and Trade-offs

| Decision | Rationale | Trade-off |
|----------|-----------|-----------|
| Single VPS deployment | Cost efficiency, operational simplicity | No HA, single point of failure |
| PostgreSQL + TimescaleDB | One database for OLTP + time-series + vectors | Higher memory usage vs. specialized stores |
| Redis for everything (cache, streams, rate limiting) | Operational simplicity | Not as durable as Kafka for event streaming |
| Monorepo (uv workspace) | Single lockfile, atomic refactors, shared CI | Larger clone, longer initial sync |
| FastAPI + async | High throughput on single process, native async DB | Python GIL limits CPU-bound work |
| Docker Compose (not K8s) for prod | Simplicity for single-node | Manual scaling, no auto-healing |

---

## High-Level Architecture Diagram

```mermaid
C4Context
    title Astraeus System Context

    Person(user, "Researcher/Analyst", "Uses web UI and API")
    System(astraeus, "Astraeus Platform", "AI-powered quant research & portfolio analysis platform")
    System_Ext(alpaca, "Alpaca Data", "Market data streaming & historical bars (read-only)")
    System_Ext(polygon, "Polygon.io", "Historical market data")
    System_Ext(yahoo, "Yahoo Finance", "Free historical data")
    System_Ext(fred, "FRED", "Economic indicators")
    System_Ext(reddit, "Reddit API", "Alternative data")
    System_Ext(llm, "LLM APIs", "Claude / GPT-4")
    System_Ext(huggingface, "HuggingFace", "NLP models (FinBERT, embeddings)")

    Rel(user, astraeus, "HTTPS / WebSocket")
    Rel(astraeus, alpaca, "REST / WebSocket")
    Rel(astraeus, polygon, "REST")
    Rel(astraeus, yahoo, "REST")
    Rel(astraeus, fred, "REST")
    Rel(astraeus, reddit, "REST")
    Rel(astraeus, llm, "REST")
    Rel(astraeus, huggingface, "Model download")
```

## Container Diagram

```mermaid
C4Container
    title Astraeus Container Diagram

    Person(user, "User")

    Container_Boundary(frontend, "Frontend") {
        Container(web, "Web App", "Next.js 16, React 19", "SPA with SSR")
    }

    Container_Boundary(gateway, "Reverse Proxy") {
        Container(caddy, "Caddy", "HTTP/2, auto-TLS", "Routes traffic, terminates TLS")
    }

    Container_Boundary(backend, "Backend Services") {
        Container(api, "API Service", "FastAPI, Python 3.14", "Main CRUD, analytics, AI copilot, recommendations")
        Container(workers, "Workers", "Python 3.14, asyncio", "Streaming, outbox relay, nightly & NLP batch")
    }

    Container_Boundary(data, "Data Layer") {
        ContainerDb(postgres, "PostgreSQL 16", "TimescaleDB + pgvector", "OLTP, time-series, embeddings")
        ContainerDb(redis, "Redis 7.2", "Cache + Streams", "Rate limiting, event bus, task queue")
        ContainerDb(minio, "MinIO", "S3-compatible", "Documents, model artifacts")
    }

    Container_Boundary(obs, "Observability") {
        Container(jaeger, "Jaeger", "Tracing", "Distributed trace collection")
        Container(prometheus, "Prometheus", "Metrics", "Time-series metrics store")
        Container(grafana, "Grafana", "Dashboards", "Visualization and alerting")
    }

    Rel(user, caddy, "HTTPS")
    Rel(caddy, web, "/")
    Rel(caddy, api, "/api/*, /ws/*")
    Rel(web, api, "REST/WS")
    Rel(api, postgres, "asyncpg")
    Rel(api, redis, "redis-py")
    Rel(api, minio, "S3 API")
    Rel(workers, postgres, "asyncpg")
    Rel(workers, redis, "Streams")
    Rel(api, jaeger, "OTLP/gRPC")
    Rel(prometheus, api, "scrape /metrics")
    Rel(grafana, prometheus, "PromQL")
```

## Request Lifecycle

```mermaid
sequenceDiagram
    participant Client
    participant Caddy
    participant API
    participant Middleware
    participant Router
    participant DB
    participant Redis

    Client->>Caddy: HTTPS Request
    Caddy->>API: HTTP (stripped TLS)
    API->>Middleware: ProxyHeaders (extract real IP)
    Middleware->>Middleware: RequestContext (bind request_id, trace_id)
    Middleware->>Middleware: RateLimit (check Redis/in-memory)
    alt Rate Limited
        Middleware-->>Client: 429 Too Many Requests
    end
    Middleware->>Router: Route to handler
    Router->>DB: Query (async SQLAlchemy)
    DB-->>Router: Result
    Router-->>API: Response
    API-->>Caddy: HTTP Response
    Caddy-->>Client: HTTPS Response
```

## Event Flow (Outbox Pattern)

```mermaid
sequenceDiagram
    participant Service
    participant DB
    participant OutboxRelay
    participant Redis Streams
    participant Consumer

    Service->>DB: INSERT data + INSERT outbox (same tx)
    DB-->>Service: Committed
    loop Every 2 seconds
        OutboxRelay->>DB: SELECT unpublished FROM outbox
        OutboxRelay->>Redis Streams: XADD event
        OutboxRelay->>DB: UPDATE outbox SET published_at = now()
    end
    Consumer->>Redis Streams: XREAD (blocking)
    Redis Streams-->>Consumer: Event payload
```

## Data Flow Overview

```mermaid
flowchart LR
    subgraph Sources
        A[Alpaca WS]
        B[Polygon REST]
        C[Yahoo Finance]
        D[FRED]
        E[Reddit]
        F[RSS/EDGAR]
    end

    subgraph Ingestion
        G[Streaming Worker]
        H[Batch Backfill]
        I[Alt-Data Ingest]
    end

    subgraph Storage
        J[(PostgreSQL + TimescaleDB)]
        K[(Redis Streams)]
        L[(MinIO)]
    end

    subgraph Processing
        M[NLP Pipeline]
        N[Feature Store]
        O[Regime Detection]
    end

    subgraph Output
        P[Portfolio Optimizer & Risk]
        Q[Recommender]
        R[AI Research Copilot]
        S[Research UI & Reports]
    end

    A --> G --> J
    B --> H --> J
    C --> H
    D --> H
    E --> I --> L
    F --> I
    I --> M --> J
    J --> N --> J
    J --> O --> J
    N --> P --> S
    N --> Q --> R
    J --> R
    R --> S
```
