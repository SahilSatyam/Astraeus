# Astraeus — Infrastructure & Hosting Evaluation

Status tags are defined in [architecture-overview.md](architecture-overview.md). This page sizes the lean v1 stack from [ADR-0002](adr/0002-cvxpy-constraint-stress-studio-pivot.md) and `arch-spine-astraeus-v1.md`. Figures marked "target" are budgets to verify, not measurements. Nothing here has been load-tested on the v1 stack.

## Workload Profile

| Workload | Character | Where it runs |
|----------|-----------|---------------|
| Portfolio and risk API (`cvxpy` solves, VaR/CVaR, stress, attribution) | CPU-bound bursts of a few seconds, one operator | `api`, off the event loop via `asyncio.to_thread` (`AD-7`) |
| Daily-bar seed from Yahoo Finance | Network-bound, short, runs once at startup or on demand | `workers` one-shot job `(Planned — E02)` |
| Reads of bars, lineage, gaps | Light SQL against TimescaleDB hypertables | `api`, `postgres` |
| Web UI and BFF proxy | Light | `web` |

There is no model inference, no streaming ingestion, and no background queue in v1.

## Target Footprint

| Resource | Target | Basis |
|----------|--------|-------|
| vCPU | 2–4 | `cvxpy` solves are single-threaded bursts; Postgres and Node idle most of the time |
| RAM | 4–8 GB | `postgres` plus `api` plus `web`; verify by measuring resident memory after a 50-asset, 5-year solve |
| Disk | Tens of GB | Daily bars for a sample basket or a few hundred symbols are small; budget growth for dumps |
| Monthly cost | About $30–$50 | Single VPS from the architecture spine; plus optional data-provider keys |
| Core `api` image | 800 MB or less compressed (`OKR-6`) | Requires removing CUDA `torch` from the dependency tree (E01 Story 3) |
| Cold start | 5 minutes or less to seeded Data Health view (`OKR-1`) | Needs auto-seed and migrations on start (E02, E05) |
| Solve latency | 5 seconds or less for 50 assets, 5 years daily (`OKR-2`) | Needs E03; 3 s solver limit and 8 s outer timeout (`AD-7`) |

### Measure before committing to a host size

1. Build the slim `api` image and record its compressed size.
2. Seed a 50-symbol, 5-year basket and time the seed.
3. Run the E03 solve fixtures (`MVO`, `CVaR`, `ERC`, `HRP`, `Black-Litterman` with all 8 constraint groups) and record p95 latency and peak RSS.
4. Pick the smallest host that leaves at least 30 percent memory headroom.

## Hosting Options for `READ_ONLY_DEMO` (`OQ-4`, open)

| Option | Fit | Trade-off |
|--------|-----|-----------|
| Same single VPS, live Postgres loaded from a pre-seeded snapshot | Simple; reuses the production stack exactly | A public endpoint runs a live database; keep `ASTRAEUS_READ_ONLY_DEMO=true` and a snapshot-only dataset |
| Separate small VPS for the demo | Isolates demo traffic from private holdings | A second host to maintain |
| Static export of pre-rendered tearsheets | Lowest runtime cost and attack surface | No interactive solves, which is the product's point |

The founder decides `OQ-4` before E05 begins.

## Simplifications Already Decided

| Change | Effect | Source |
|--------|--------|--------|
| Drop the cache service and object store from core Compose | Removes two stateful services; rate limiting is in process | `AD-2` |
| Drop vector search | Plain TimescaleDB image works | `AD-2` |
| Remove NLP, RAG, and agent packages from `apps/api` | Image shrinks from multiple GB toward 800 MB | `AD-1` |
| Seed with a one-shot job instead of a resident worker fleet | No always-on worker memory | `AD-2` |
| Observability stack optional | Prometheus, Grafana, and Jaeger are add-ons, not required | [observability.md](observability.md) |

## Current-State Cost Drivers (to be removed)

`infra/docker/compose.prod.yml` still gives `postgres` a 4 GB limit and `workers` a 4 GB limit, and still defines legacy cache and object-store services. These limits reflect the pre-pivot design and should not be used to size a v1 host. See [deployment-architecture.md](deployment-architecture.md).

## Pruned / Non-Goals

The 2–4 GB NLP model memory budget, the streaming and event-bus sizing, and the 500-concurrent-user target are `[Pruned / Removed]`. Astraeus is a single-operator tool with an optional read-only demo, not a multi-tenant service. Any future concurrency claim must come from a measured load test on the v1 stack.
