# Observability

Status tags are defined in [architecture-overview.md](architecture-overview.md). Observability covers all three showcase pillars so evaluators can inspect real latency, solver truth, GPU/RAG quality, and LangGraph step traces.

## Components

| Pillar | Implementation | Status |
|---|---|---|
| Logs | `structlog`, JSON by default (`ASTRAEUS_OBS_LOG_FORMAT=json`/`console`). | `[Current / Live]` |
| Request context | `RequestContextMiddleware` binds `request_id`, `trace_id`, `span_id`; echoes `x-request-id`. | `[Current / Live]` |
| Traces | OpenTelemetry SDK + OTLP (`ASTRAEUS_OBS_OTLP_ENDPOINT`); FastAPI, SQLAlchemy, asyncpg, httpx instrumented. | `[Current / Live]` |
| HTTP metrics | `GET /metrics` (`prometheus-fastapi-instrumentator`). | `[Current / Live]` |
| Market-data metrics | `libs/marketdata/astraeus_marketdata/metrics.py` (ingest rows, duration, gaps, DLQ, hash collisions, adjustment lag). | Library `[Current / Live]`; verify registry wiring |
| Dashboards | Grafana `api-red.json`, `market-data.json` (optional `obs` profile). | `[Current / Live]` |

## Service-Level Indicators (All 3 Pillars)

| SLI | Source | Target / Invariant | Status |
|---|---|---|---|
| `cvxpy` solve latency & timeouts | Histogram by optimizer + 8 s timeout counter | 5 s target / 8 s hard timeout (`AD-7`) | `(M1)` |
| Solver status counts | Counter labelled `optimal`, `infeasible`, `unbounded`, `solver_error` | Every non-optimal status visible (`INV-5`) | `(M1)` |
| Backtest / HMM runtime | Histogram per strategy/window | Logged & traced per run | `(M2)` |
| RAG retrieval latency & quality | Query histogram + `rag_eval_runs` (`Recall@5`, `MRR`, faithfulness) | Backed by runnable eval script (`INV-9`) | `(M3)` |
| GPU VRAM & NLP throughput | `gpu-worker` structured logs (`docs/sec`, peak MB VRAM) | Peak NLP `<= 3.0 GB` on RTX 4050 | `(M3)` |
| LangGraph node telemetry | `agent_steps` (latency, tokens, USD, tool status, `blocked_injection`) + OTel spans | Zero silent loops; hard budget exit (`INV-8`) | `(M4)` |
| Auth & demo guard | `401`, `403` (`astraeus.api.read_only_demo`), `429`, `5xx` | Zero unauthenticated non-health `200` (`INV-3`, `INV-7`) | Partly live; counters `(M0)` |

## Logging Rules

- One JSON object per line with `timestamp`, `level`, `event`, `request_id`, `trace_id`.
- Never log secrets, JWTs, or raw private holdings payloads.
- Error responses carry `trace_id` inside `application/problem+json`.
- For LangGraph runs, record structured step IDs, tool run IDs, and `chunk_id` lists — never dump unbounded raw document corpora into logs.
