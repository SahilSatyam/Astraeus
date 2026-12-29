# Observability

Status tags are defined in [architecture-overview.md](architecture-overview.md). Observability exists to measure the v1 objectives: startup seed time (`OKR-1`), `cvxpy` solve latency and solver outcomes (`OKR-2`, `INV-5`), and auth outcomes (`OKR-3`, `INV-3`, `INV-7`).

## Components

| Pillar | Implementation | Status |
|--------|----------------|--------|
| Logs | `structlog`, JSON by default (`ASTRAEUS_OBS_LOG_FORMAT=json`, `console` for local reading). Level from `ASTRAEUS_OBS_LOG_LEVEL`. | `[Current / Live]` |
| Request context | `RequestContextMiddleware` binds `request_id` (from `x-request-id` or a new UUID) and `trace_id` and `span_id` to every log line, and echoes `x-request-id` on the response. | `[Current / Live]` |
| Traces | OpenTelemetry SDK with OTLP export to `ASTRAEUS_OBS_OTLP_ENDPOINT` (default `http://localhost:4317`), sampling from `ASTRAEUS_OBS_SAMPLE_RATE`. FastAPI, SQLAlchemy, asyncpg, and httpx are instrumented. `healthz`, `readyz`, and `metrics` are excluded. | `[Current / Live]` |
| Metrics endpoint | `GET /metrics` from `prometheus-fastapi-instrumentator`, with request count and latency by handler. Health and metrics paths are excluded. | `[Current / Live]` |
| Market-data metrics | `libs/marketdata/astraeus_marketdata/metrics.py` defines ingest rows, runs, duration, open gaps, DLQ depth, hash collisions, and adjustment lag. | `[Current / Live]` as library code; confirm they are registered in the served registry before charting |
| Dashboards | Grafana provisioning has `api-red.json` and `market-data.json`. Prometheus scrapes `api:8000` and `workers:8001`. | `[Current / Live]` in the dev compose stack. Optional add-ons. |

The collector, Prometheus, Grafana, and Jaeger containers are optional. The API runs without them; OTLP export simply has no receiver.

## v1 Service-Level Indicators

| SLI | Source | Objective | Status |
|-----|--------|-----------|--------|
| Cold start to seeded Data Health view | Seed job duration and log timestamps | 5 minutes or less (`OKR-1`) | `(Planned — E02)`; measured by a timed smoke script |
| `/portfolio/*` solve latency | Latency histogram per route, labelled by optimizer | 5 seconds or less Good, 15 seconds or less Passable (`OKR-2`) | `(Planned — E03)` |
| Solver outcome | Counter labelled `optimal`, `infeasible`, `unbounded`, `solver_error` | Every non-optimal outcome is visible, never hidden (`INV-5`) | `(Planned — E03)` |
| Solve timeouts | Counter for the 8 s outer timeout | Alert on a sustained rate | `(Planned — E03)` |
| Auth outcomes | Counters for `401`, `403`, `429`, `5xx` by route | Zero unauthenticated `200` on non-health routes (`OKR-3`, `INV-3`) | Partly available from the instrumentator's status-code labels; dedicated counters `(Planned — E01 Story 3)` |
| Demo-mode blocks | Count of `403` with `code=astraeus.api.read_only_demo` | Mutations blocked (`INV-7`) | Derivable from logs and status codes today |
| Data freshness | Open gaps, DLQ depth, adjustment lag | Zero open gaps for the seeded basket | `[Current / Live]` library metrics |

## Logging Conventions

- One JSON object per line with `timestamp`, `level`, `event`, `request_id`, `trace_id`.
- Never log secrets, tokens, or uploaded holdings contents. Log counts and tickers only when needed.
- Error responses carry `trace_id` in `application/problem+json`, so a user report maps to a trace.

## Tracing a Slow Solve `(Planned — E03)`

1. Find the `trace_id` in the response body or the `x-request-id` header.
2. Search the log for that `trace_id`.
3. Open the trace in Jaeger (dev) or your OTLP backend. Look for the `to_thread` solve span versus the database read span.

## Pruned / Non-Goals

LLM token and cost tracking, agent-run traces, and stream-lag metrics are `[Pruned / Removed]`. The metric that counts streamed bars in `libs/marketdata` and the workers' scrape target on port 8001 belong to deferred streaming (`OQ-2`) and a worker model that v1 replaces with a one-shot seed job.
