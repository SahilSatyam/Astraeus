---
type: initiative
title: "Astraeus v1 — Local-First Quant & Portfolio Risk Studio"
okrs:
  - OKR-1
  - OKR-2
  - OKR-3
  - OKR-4
  - OKR-5
  - OKR-6
sources:
  - _bmad-output/initiative-astraeus-v1/prd-astraeus-v1/prd-astraeus-v1.md
  - _bmad-output/initiative-astraeus-v1/research-solo-quant-workbench-niche/research-solo-quant-workbench-niche.md
  - docs/strategic-evolution-baseline.md
  - company/decisions/2026-12-05-analysis-only-scope.md
companions:
  - _bmad-output/initiative-astraeus-v1/prd-astraeus-v1/prd-astraeus-v1.md
  - _bmad-output/initiative-astraeus-v1/arch-spine-astraeus-v1/arch-spine-astraeus-v1.md
risk: high
---

# Astraeus v1 — Local-First Quant & Portfolio Risk Studio

## Description

Astraeus v1 stabilizes the existing FastAPI + Next.js + `cvxpy` monorepo into a self-hosted, local-first quantitative research and portfolio risk workbench (`E01`–`E05`), anchored on [prd-astraeus-v1.md](prd-astraeus-v1/prd-astraeus-v1.md) and [strategic-evolution-baseline.md](../../docs/strategic-evolution-baseline.md). It pairs zero-key Yahoo Finance market data seeding and point-in-time backtesting with private CSV holdings import, factor/tail-risk attribution, and interactive `cvxpy` optimization diagnostics, while pruning ~60% of dead execution and multi-agent scaffolding.

## Outcome

A solo quant analyst or hiring evaluator clones Astraeus, launches a working stack with zero paid API keys in `<= 5 min` (`OKR-1`), imports private CSV holdings to run `cvxpy` portfolio optimization and risk tearsheets in `<= 5 s` (`OKR-2`), and verifies `0` P0 math/PIT or security defects (`OKR-3`, `OKR-5`).

## OKRs

| ID | Measure | Baseline | Passable | Good | Excellent | How Measured | Owning Children |
| --- | --- | --- | --- | --- | --- | --- | --- |
| OKR-1 | Cold-clone to seeded Data Health & Portfolio Tearsheet time (zero paid keys) | Fails (`404` routes, broken seed) | `<= 10 min` on clean laptop | `<= 5 min` (`make dev` / `compose up`) | `<= 2 min` prebuilt images | Timed CI/fresh-VM smoke script per release | E01, E02, E03, E05 |
| OKR-2 | CSV holdings import to solved `cvxpy` allocation + risk tearsheet latency (50 assets, 5y daily) | `0` API portfolio routes | `<= 15 s` with clear solver error on infeasibility | `<= 5 s` end-to-end API + UI render | `<= 2 s` with warm factor covariance | API histogram + E2E timing per PR | E03 |
| OKR-3 | Unauthenticated non-health endpoints & arbitrary SQL DDL/DML routes | `27/32` unauthenticated; `2` SQL DDL routes | `0` SQL DDL/DML routes; auth enforced in `prod` | `100%` protected routes covered by auth/RBAC tests | Automated security scan + penetration checklist pass | FastAPI route audit test on every CI push | E01 |
| OKR-4 | Automated CI execution across retained Python suite and Next.js web app | `238/940` Python tests; `0%` Web checks | `100%` retained unit tests + `tsc` + `next build` pass | Full retained Python unit+integration + `vitest` + Playwright smoke pass | Coverage `>= 80%` on `quant`/`portfolio` + property checks | GitHub Actions workflow gate before deploy | E01, E02, E03, E04 |
| OKR-5 | Quantitative math & PIT parity against reference fixtures | Known defects in betas, VaR 100x, NAV costs, HMM order, adjustments | `0` P0 math/PIT defects across regression suite | All `5` fixed subsystems match analytical/reference fixtures within `1e-6` | Property-based invariants verified across 10k randomized histories | `pytest` numerical & PIT regression suite per PR | E02, E03, E04 |
| OKR-6 | Core API Docker image footprint (without optional AI extras) | Multi-GB CUDA `torch` bloat | `<= 1.5 GB` compressed image | `<= 800 MB` compressed image | `<= 450 MB` multi-stage slim image | CI Docker build size check per release | E01, E05 |

## Capabilities

| ID | Capability / Workstream | Owning Children | OKRs Moved |
| --- | --- | --- | --- |
| CAP-1 | Hardened API Auth, Contracts, Pruned Monorepo & Full CI (`E01`) | E01 (`epic-stage0-security-pruning-ci`) | OKR-1, OKR-3, OKR-4, OKR-6 |
| CAP-2 | Zero-Key PIT Market Data Ingestion, Corporate Adjustments & Universe Queries (`E02`) | E02 (`epic-pit-marketdata-universe`) | OKR-1, OKR-4, OKR-5 |
| CAP-3 | Portfolio CSV Import, `cvxpy` Optimization Studio & Factor/Tail Risk Tearsheets (`E03`) | E03 (`epic-portfolio-cvxpy-risk-studio`) | OKR-1, OKR-2, OKR-4, OKR-5 |
| CAP-4 | Cost-Honest Strategy Backtest Lab & Chronological HMM Regime Analysis (`E04`) | E04 (`epic-backtest-regime-lab`) | OKR-4, OKR-5 |
| CAP-5 | Single-Command Self-Hosted Compose Deployment & Read-Only Demo Mode (`E05`) | E05 (`epic-self-hosted-ops-demo`) | OKR-1, OKR-6 |

## Invariants

- **INV-1 — Strict Analysis-Only Boundary:** FastAPI and Next.js shall reject order submission, broker credential storage, and live or paper trade routing across all routes.
- **INV-2 — Point-in-Time Knowledge Discipline:** WHEN a caller queries `AdjustedBar`, `Security`, or features for `as_of`, the Data Service shall exclude records with `knowledge_ts` after `as_of`.
- **INV-3 — Fail-Closed API Security:** IF a request hits a non-health `prod` route without credentials outside `READ_ONLY_DEMO` GET routes, THEN FastAPI shall return `401`.
- **INV-4 — No Dynamic SQL DDL/DML Routes:** FastAPI shall expose zero routes that construct or execute dynamic SQL DDL or table-altering DML from user input.
- **INV-5 — Explicit Solver Diagnostics:** IF `cvxpy` returns a non-optimal status, THEN the Portfolio Service shall record and return that raw status on `OptimizationRun` without weights.
- **INV-6 — Verification Gate Floor:** IF `OKR-3` Passable or `OKR-4` Passable fails, THEN GitHub Actions CI shall block deployment.
- **INV-7 — Read-Only Demo Guard:** WHILE `READ_ONLY_DEMO` is active, FastAPI shall reject non-health mutation requests with `403 Forbidden`.

## Done when

- Cold-clone startup via `make dev` or `docker compose up` reaches working Data Health and Portfolio Risk views in `<= 5 min` (`OKR-1` Good) with `apps/api` core image `<= 800 MB` (`OKR-6` Good).
- Importing a 50-asset, 5-year daily CSV yields solved `cvxpy` weights, factor attribution, and risk tearsheet in `<= 5 s` (`OKR-2` Good) while honoring `INV-5` on infeasibility.
- CI passes all retained Python unit/integration tests and Next.js `vitest`/`tsc`/`next build`/Playwright smoke checks (`OKR-4` Good), blocks on `INV-6`, enforces `0` dynamic SQL DDL/DML routes (`INV-4`, `OKR-3`), and verifies `1e-6` math/PIT parity (`OKR-5` Good).
- Production single-VPS Compose and optional `READ_ONLY_DEMO` deployment enforce `INV-1`, `INV-3`, and `INV-7` and pass encrypted backup/`pg_restore` verification.

## Boundaries

- Non-goal: Live or paper order execution, broker integrations, OMS, or kill-switches (`company/decisions/2026-12-05-analysis-only-scope.md`).
- Non-goal: Multi-tenancy, self-serve user signup/OAuth funnels, or Stripe billing.
- Non-goal: Multi-agent LLM debate/orchestration (`libs/recommender`, `/approve`, `WorkflowOrchestrator`, `TopicModeler`).
- Non-goal: Kubernetes, Kafka, or Redpanda infrastructure.
- Deferred: Optional single-call EDGAR/RSS research briefs (`--profile ai`, `OQ-1`) and real-time WebSocket bar streaming (`StreamingWorker`, `OQ-2`).
- Touch point: Yahoo Finance (`yfinance`) — unauthenticated historical OHLCV and split/dividend actions; owner: `epic-pit-marketdata-universe`.
- Touch point: Polygon / Alpaca / FRED — optional user-keyed historical bars and macro series; owner: `epic-pit-marketdata-universe`.
- Touch point: Local Portfolio CSV/JSON — analyst-uploaded holdings rows; owner: `epic-portfolio-cvxpy-risk-studio`.
- Touch point: Caddy Reverse Proxy — TLS termination, `X-Forwarded-For` forwarding, and `/api/*` routing; owner: `epic-self-hosted-ops-demo`.

## References

- prd — `_bmad-output/initiative-astraeus-v1/prd-astraeus-v1/prd-astraeus-v1.md`, sections OKRs, Invariants, Capabilities Matrix, Epic map
- architecture — `_bmad-output/initiative-astraeus-v1/arch-spine-astraeus-v1/arch-spine-astraeus-v1.md`, sections Invariants and decisions (`AD-1`–`AD-7`), Consistency conventions, Structural seed and operations
- research — `_bmad-output/initiative-astraeus-v1/research-solo-quant-workbench-niche/research-solo-quant-workbench-niche.md`, sections Executive Summary, Recommendations
- baseline — `docs/strategic-evolution-baseline.md`, sections 3–5
- decision — `company/decisions/2026-12-05-analysis-only-scope.md`

## Notes

- Assumption: Selected Initiative altitude prioritizing `E01` -> `E02` -> `E03` (`Portfolio & cvxpy Risk Studio` wedge) with AI/NLP briefs deferred to `Later` (`prd-astraeus-v1.md`).
- Assumption: `OKR-1`–`OKR-6` target bands (`<= 5 min` startup, `<= 5 s` solve, `<= 800 MB` image, `1e-6` parity) are proposed engineering benchmarks pending founder confirmation.
- Assumption: `READ_ONLY_DEMO` (`E05`, `INV-7`) is included in v1 to support a public portfolio showcase alongside single-operator self-hosting.
- Decision (2026-12-05): Prune dead/AI packages (`recommender`, `agent_runtime`, `ensemble`, `rag`, `nlp`, `altdata`, `entities`) from core API while keeping surviving `astraeus_*` package names unchanged (`arch-spine` `AD-1`).
- Decision (2026-12-05): Drop Redis, MinIO, and `pgvector` from default Compose; use `InMemoryRateLimiter` and one-shot `workers` seeding (`arch-spine` `AD-2`).
- Open question: `OQ-1` — Should optional single-call EDGAR/RSS research briefs (`--profile ai`) be built post-`E05` or permanently dropped? Owner: Founder + John (`bmad-agent-pm`), needed post-`E05`.
- Open question: `OQ-2` — Should `StreamingWorker` remain archived or return as an optional daemon? Owner: Founder + Winston (`bmad-agent-architect`), needed post-`E05`.
- Open question: `OQ-3` — Should `libs/portfolio` also ship as a standalone `uv`/`marimo` CLI alongside `docker compose up`? Owner: Founder + John (`bmad-agent-pm`), needed after `E03` feedback.
- Open question: `OQ-4` — Should `READ_ONLY_DEMO` run against a pre-seeded `PostgreSQL + TimescaleDB` snapshot on a single VPS or a static export? Owner: Founder + Winston (`bmad-agent-architect`), needed before `E05` inception.
- Open question: `OQ-5` — Which default `cvxpy` OSS solver (`CLARABEL`, `HIGHS`, or `SCS`) gives the best convergence on cardinality/CVaR constraints? Owner: Amelia (`bmad-agent-dev`), needed during `E03` inception.
