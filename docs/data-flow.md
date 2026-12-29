# Data Flow

Status tags are defined in [architecture-overview.md](architecture-overview.md). Astraeus v1 has three flows. Flows 2 and 3 are partly planned, so each step is tagged.

## Flow 1 — Zero-Key Market Data Seed (E02)

A one-shot `workers` job pulls daily bars and corporate actions from Yahoo Finance (`yfinance`, no API key), adjusts them, and stores them point-in-time.

```mermaid
flowchart LR
    YF["Yahoo Finance (yfinance)"] --> AD["adapters/yahoo.py"]
    AD --> ING["run_ingestion: SHA-256 payload hash"]
    ING --> LIN[("data_lineage")]
    ING -->|"validation failure"| DLQ[("DLQ")]
    ING --> RAW[("market_bars_raw")]
    RAW --> ADJ["adjustments.py: proportional split and dividend adjustment"]
    ADJ --> BAR[("market_bars_adjusted: AdjustedBar")]
    ING --> GAP["gap detection with exchange calendars"]
    GAP --> GAPS[("data_gaps")]
```

| Step | Status |
|------|--------|
| Yahoo adapter, ingestion with hashing and lineage, DLQ, gap detection, hypertables | `[Current / Live]` in `libs/marketdata` |
| `POST /md/backfill` on-demand trigger and read routes `/md/lineage`, `/md/gaps`, `/md/bars`, `/md/dlq` | `[Current / Live]` |
| Proportional (geometric) dividend adjustment and `vwap` scaling | `(Planned — E02)` |
| Auto-seed of a sample basket on startup with no keys | `(Planned — E02)` |
| Optional Polygon, Alpaca, and FRED adapters with user keys | `[Current / Live]` adapters, wiring `(Planned — E02)` |

Manual seeding today: `make backfill SYMBOLS=SPY,AAPL START=2024-01-01 END=2024-12-31` (runs `scripts/md-backfill.py`).

All writes honor `INV-2`: each row carries `event_ts` and `knowledge_ts`.

## Flow 2 — Private Holdings to Risk Tearsheet (E03)

The analyst uploads a CSV or JSON of holdings. The browser never talks to FastAPI directly. Every call goes through the Next.js BFF at `/api/proxy/*`, which signs a short-lived HS256 JWT.

```mermaid
sequenceDiagram
    participant U as Analyst browser
    participant W as Next.js BFF proxy
    participant A as FastAPI
    participant T as asyncio.to_thread
    participant D as PostgreSQL
    U->>W: "POST /api/proxy/portfolio/holdings (CSV or JSON)"
    W->>A: "POST /portfolio/holdings with HS256 JWT, 300 s or less"
    A->>D: validate tickers against Security, store PortfolioHoldings
    U->>W: "POST /api/proxy/portfolio/optimize"
    W->>A: "POST /portfolio/optimize"
    A->>D: read AdjustedBar with knowledge_ts <= as_of
    A->>T: "cvxpy solve (3 s solver limit, 8 s outer timeout)"
    T-->>A: "weights and raw solver status"
    A->>D: store OptimizationRun with raw status
    A-->>W: "result, or problem+json with raw status"
    U->>W: "GET /api/proxy/portfolio/tearsheet"
    W->>A: "stress, VaR/CVaR, attribution, export"
    A-->>U: "HTML or PDF tearsheet"
```

| Step | Status |
|------|--------|
| BFF proxy that mints HS256 JWTs | `[Current / Live]` (`apps/web/src/app/api/proxy/[...path]/route.ts`) |
| `/portfolio/*` routes, CSV import, `OptimizationRun` persistence, tearsheet export endpoint | `(Planned — E03)` |
| Optimizers, constraints, stress scenarios, VaR/CVaR, attribution, report builders | `[Current / Live]` in `libs/portfolio`, not yet reachable over HTTP |
| Interactive infeasibility diagnostics, binding constraints, shadow prices | `(Planned — E03)` |

`INV-5`: for `infeasible`, `unbounded`, or `solver_error`, the response carries the raw status and no weights.

## Flow 3 — `READ_ONLY_DEMO` Request Flow (E05)

With `ASTRAEUS_READ_ONLY_DEMO=true`, a public visitor can browse a pre-seeded instance but cannot change anything (`INV-7`).

```mermaid
flowchart TD
    V["Visitor"] --> C["Caddy"]
    C --> W["Next.js BFF proxy"]
    W -->|"GET or HEAD, no credentials"| A["FastAPI"]
    W -->|"POST, PUT, PATCH, DELETE"| BLK1["403 from BFF"]
    A --> M{"ReadOnlyDemoMiddleware"}
    M -->|"mutating method, non-health path"| BLK2["403 application/problem+json: astraeus.api.read_only_demo"]
    M -->|"GET or HEAD"| AUTH["get_current_user resolves Role.VIEWER"]
    AUTH --> R["Read-only handler"]
```

| Step | Status |
|------|--------|
| `ReadOnlyDemoMiddleware` returns `403` on `POST`, `PUT`, `PATCH`, `DELETE` except health paths | `[Current / Live]` |
| `AuthSettings.read_only_demo` resolves anonymous `GET`/`HEAD` as `Role.VIEWER` | `[Current / Live]` |
| BFF passes unauthenticated `GET`/`HEAD` in demo mode and returns `403` on mutations | Specified in `AD-5`; verify in `apps/web` before relying on it |
| Pre-seeded snapshot hosting (`OQ-4`) | `(Planned — E05)` |

## Pruned / Non-Goals

Real-time streaming, outbox-to-stream event relays, and document ingestion pipelines are not v1 flows. Streaming is `[Deferred]` (`OQ-2`). The outbox table and relay code still exist in `libs/marketdata` and `apps/workers` and are slated for removal or archival in E01 Story 3.
