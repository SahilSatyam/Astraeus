---
title: "Astraeus v1 — Local-First Quant & Portfolio Risk Studio"
template: prd
label: "Initiative PRD"
version: 1.5.0
status: final
created: "2026-12-05"
updated: "2026-12-05"
sources:
  - docs/strategic-evolution-baseline.md
  - company/decisions/2026-12-05-analysis-only-scope.md
  - company/company.md
  - company/founder.md
  - _bmad-output/initiative-astraeus-v1/research-solo-quant-workbench-niche/research-solo-quant-workbench-niche.md
---

# Astraeus v1 — Local-First Quant & Portfolio Risk Studio

## Table of Contents

- [Problem and users](#problem-and-users) — Problem framing, primary solo operator, and non-users
- [Journeys](#journeys) — End-to-end capability flows (`UJ-1`–`UJ-3`)
- [Scope and non-goals](#scope-and-non-goals) — In/later/never scope, existing codebase delta, and release sizing
- [OKRs](#okrs) — Graded outcomes (`OKR-1`–`OKR-6`) and counter-metrics
- [Invariants](#invariants) — Binary system rules (`INV-1`–`INV-7`)
- [Shared nouns and seams](#shared-nouns-and-seams) — Cross-epic entities, relationships, and external boundaries
- [Capabilities Matrix](#capabilities-matrix) — Capability-to-epic-to-OKR mapping (`CAP-1`–`CAP-5`)
- [Epic map](#epic-map) — Shippable vertical slices (`E01`–`E05`) and sequencing
- [Deferred decisions and risks](#deferred-decisions-and-risks) — Open questions (`OQ-1`–`OQ-5`) and initiative risks
- [Assumptions](#assumptions) — Autonomous decisions requiring founder confirmation

## Problem and users

Engineering leaders, designers, and coding agents building Astraeus v1 read this contract, anchored on [strategic-evolution-baseline.md](../../../docs/strategic-evolution-baseline.md) and [research-solo-quant-workbench-niche.md](../research-solo-quant-workbench-niche/research-solo-quant-workbench-niche.md).

Independent quant analysts and technical investors hit a fragmented gap between Python optimization libraries and hosted web tools. Cloud portfolio tools such as Portfolio Visualizer gate multi-asset runs behind $30–$55/month tiers and require uploading private holdings to third-party servers, while free browser tools (`Testfol.io`) lack custom `cvxpy` risk constraints and factor attribution. Python libraries solve parts of the math—`Riskfolio-Lib` (`cvxpy`) lacks a persistent bar store and web UI, `QuantStats` exports static single-benchmark HTML, `OpenBB` (wound down commercially in August 2026) has no native backtester or `cvxpy` optimizer, and `QuantConnect LEAN` gates its CLI behind a paid seat with no local browser UI. Meanwhile, Astraeus already holds a tested `cvxpy` portfolio core (`528` passing tests in `libs/portfolio`), but broken API routes, unauthenticated SQL endpoints, broken Next.js navigation, unadjusted price bars, and unbacked AI/execution scaffolding currently block both local utility and engineering credibility.

**Primary users:**
- **Solo Quant Analyst / Developer (Primary):** Clones Astraeus locally or runs it on a single VPS to import private CSV holdings, verify clean market data, run cost-honest backtests, and interactively tune `cvxpy` portfolio constraints and factor attribution without paid API keys.
- **Technical Reviewer / Hiring Evaluator (Secondary):** Inspects the repository, CI checks, and an optional hosted read-only demo to verify production full-stack and quantitative systems engineering.

**Non-users:** Live or paper algorithmic traders needing broker routing (`Freqtrade`, `OpenAlgo`), non-coding ETF hobbyists satisfied with public browser calculators (`Testfol.io`), and multi-tenant SaaS teams.

## Journeys

```mermaid
flowchart TD
    Start["Clone Repo & Run Single Startup Command"] --> UJ1["UJ-1: Auto-Seed Basket & Verify Data Health (E01, E02)"]
    UJ1 --> Choice{"Analyst Goal"}
    Choice -->|"Private Holdings & Risk"| UJ2["UJ-2: Import CSV -> Risk Tearsheet -> cvxpy Lab (E03)"]
    Choice -->|"Strategy Validation"| UJ3["UJ-3: Cost-Honest Backtest & Regime Check (E04)"]
    UJ2 --> Demo["Publish Read-Only Demo or Local Report (E05)"]
    UJ3 --> Demo
```

- **UJ-1 — Zero-Key First Run (`E01`, `E02`):** A solo analyst runs one startup command locally. The platform applies database migrations, seeds a sample equity/ETF basket from Yahoo Finance with split/dividend adjustments and gap checks, and opens a working Data Health view with zero required paid API keys.
- **UJ-2 — Private Portfolio Diagnostics & `cvxpy` Stress Test (`E03`):** The analyst uploads a local CSV of portfolio holdings. The system computes historical/t-copula VaR/CVaR, multi-factor attribution, and Brinson-Fachler decomposition, then lets the analyst tune `cvxpy` optimization objectives (`MVO`, `Black-Litterman`, `CVaR`, `HRP`, `ERC`) and inspect explicit solver diagnostics before exporting a tearsheet.
- **UJ-3 — Cost-Honest Strategy & Regime Evaluation (`E04`):** The analyst runs a strategy across the point-in-time universe with NAV-normalized transaction costs, walk-forward splits, PSR/DSR metrics, and chronological HMM regime labels, comparing risk-adjusted drawdowns against a benchmark without look-ahead leakage.

## Scope and non-goals

### In now (v1)
- Security triage, contract fixes, dead-code pruning (~60% scope cut), and full Python + Web CI (`E01`).
- Zero-key Yahoo Finance market-data backfill with proportional adjustments, bitemporal PIT universe queries, and optional Polygon/Alpaca/FRED adapters (`E02`).
- Portfolio & Risk Studio (`E03`): CSV/JSON holdings import, `cvxpy` optimization (`MVO`, `Black-Litterman`, `CVaR`, `HRP`, `ERC`), explicit solver failure surfacing, factor/Brinson attribution, VaR/CVaR, and tearsheet export.
- Cost-Honest Backtest & Regime Lab (`E04`): reconciled `VectorizedEngine` cost scaling, fixed `Momentum12_1` & PSR/DSR math, and chronological HMM regimes.
- Single-VPS Docker Compose + Caddy deployment with optional `READ_ONLY_DEMO` mode (`E05`).

### Later (Deferred with explicit re-entry triggers)
- **Single-call Evidence-Grounded Research Briefs (optional `ai` profile):** Re-enter only after `E01`–`E05` pass all `OKR` Good bands and when a validated need for EDGAR/RSS `chunk_id`-cited synthesis is demonstrated (`OQ-1`).
- **Real-time WebSocket bar streaming (`StreamingWorker`):** Re-enter only if intraday monitoring becomes an active user requirement (`OQ-2`).

### Never (Explicit non-goals)
- Live or paper order execution, broker adapters, OMS, or kill-switches (per [2026-12-05-analysis-only-scope.md](../../../company/decisions/2026-12-05-analysis-only-scope.md)).
- Multi-tenancy, self-serve user signup/OAuth funnels, or Stripe billing.
- Multi-agent LLM debate/orchestration (`libs/recommender`, `/approve`, `WorkflowOrchestrator`, `TopicModeler`).
- Kubernetes, Kafka, or Redpanda infrastructure.

### Delta on Existing Codebase

| Area | Stays As Is | Changes | Added | Must Not Change |
|---|---|---|---|---|
| **Portfolio Core (`libs/portfolio`)** | `cvxpy` optimizers, HRP/ERC, t-copula VaR/CVaR, Brinson math | Fix `_estimate_asset_betas()` & 100x VaR unit scale | `apps/api` portfolio routes, CSV import, solver diagnostics UI | Deterministic pure-Python math independence |
| **Market Data & PIT (`libs/marketdata`, `universe`, `features`)** | Bitemporal `event_ts`/`knowledge_ts` schema, `DataLineage`, `DLQ` | Fix proportional `adjustments.py`, `vwap`, `universe.members()`, `factors.py` | Auto-seeded zero-key Yahoo basket on boot | Bitemporal PIT guarantee (`knowledge_ts <= as_of`) |
| **API, Contracts & Web (`apps/api`, `apps/web`, `libs/contracts`)** | FastAPI + Next.js 16 + Tailwind 4 + TanStack Query | Fix `TYPE_CHECKING` imports, auth/RBAC, proxy order, route URLs, `PriceChart` | Working Data Health, Portfolio Studio, Backtest Lab, `READ_ONLY_DEMO` | Single-operator local/VPS deployment model |
| **Pruned & Consolidated Scope** | Core Postgres + TimescaleDB | Remove `recommender`, `hitl`, `WorkflowOrchestrator`, `TopicModeler`, CUDA `torch` from core API, 8 dead UI pages; drop `pgvector`/`Redis` from core v1 unless needed for rate-limit state; refine 19-to-7 lib consolidation in `arch-spine` | Root `.dockerignore`, truthful `README.md` | — |

**Release sizing check:** Even with ~60% pruning, five epics (`E01`–`E05`) are ambitious for one solo engineer. `E01`–`E03` form the minimal viable showcase and utility release (`Portfolio & Risk Studio` MVP); `E04` and `E05` follow cleanly as independent vertical increments without blocking `E03` validation.

## OKRs

- **Objective 1 — Deliver trustworthy, zero-friction solo analytical utility in under five minutes.**
- **Objective 2 — Meet production engineering and mathematical correctness bars worthy of a public showcase.**

| ID | Key Result | Baseline Today | Passable (Ship Floor) | Good (Target) | Excellent (Stretch) | Measurement & Timing | Owning Epics |
|---|---|---|---|---|---|---|---|
| **OKR-1** | Cold-clone to seeded Data Health & Portfolio Tearsheet time (zero paid keys) | Fails (`404` routes, broken seed) | `<= 10 min` on clean laptop | `<= 5 min` (`make dev` / `compose up`) | `<= 2 min` prebuilt images | Timed CI/fresh-VM smoke script per release | `E01`, `E02`, `E03`, `E05` |
| **OKR-2** | CSV holdings import to solved `cvxpy` allocation + risk tearsheet latency (50 assets, 5y daily) | `0` API portfolio routes | `<= 15 s` with clear solver error on infeasibility | `<= 5 s` end-to-end API + UI render | `<= 2 s` with warm factor covariance | API histogram + E2E timing per PR | `E03` |
| **OKR-3** | Unauthenticated non-health endpoints & arbitrary SQL DDL/DML routes | `27/32` unauthenticated; `2` SQL DDL routes | `0` SQL DDL/DML routes; auth enforced in `prod` | `100%` protected routes covered by auth/RBAC tests | Automated security scan + penetration checklist pass | FastAPI route audit test on every CI push | `E01` |
| **OKR-4** | Automated CI execution across retained Python suite and Next.js web app | `238/940` Python tests; `0%` Web checks | `100%` retained unit tests + `tsc` + `next build` pass | Full retained Python unit+integration + `vitest` + Playwright smoke pass | Coverage `>= 80%` on `quant`/`portfolio` + property checks | GitHub Actions workflow gate before deploy | `E01`, `E02`, `E03`, `E04` |
| **OKR-5** | Quantitative math & PIT parity against reference fixtures | Known defects in betas, VaR 100x, NAV costs, HMM order, adjustments | `0` P0 math/PIT defects across regression suite | All `5` fixed subsystems match analytical/reference fixtures within `1e-6` | Property-based invariants verified across 10k randomized histories | `pytest` numerical & PIT regression suite per PR | `E02`, `E03`, `E04` |
| **OKR-6** | Core API Docker image footprint (without optional AI extras) | Multi-GB CUDA `torch` bloat | `<= 1.5 GB` compressed image | `<= 800 MB` compressed image | `<= 450 MB` multi-stage slim image | CI Docker build size check per release | `E01`, `E05` |

### Counter-Metrics
- **Quantitative Fidelity Guardrail (keeps `OKR-2` speed honest):** `cvxpy` optimization endpoints must never silently coerce infeasible constraints or substitute equal-weight fallbacks without surfacing solver status (`infeasible`, `unbounded`, `solver_error`) to the user.
- **Test Truthfulness Guardrail (keeps `OKR-4` pass rate honest):** CI workflows shall never append `|| [ $? -eq 5 ]`, skip unmarked tests, or pass via mocked database layers on integration suites.

## Invariants

*(Service actor mapping: `FastAPI` = `apps/api`; `Next.js` = `apps/web`; `Data Service` = `libs/marketdata`, `libs/universe`, `libs/features`; `Portfolio Service` = `libs/portfolio`; `GitHub Actions CI` = `.github/workflows`.)*

- **INV-1 — Strict Analysis-Only Boundary:** FastAPI and Next.js shall reject order submission, broker credential storage, and live or paper trade routing across all routes.
- **INV-2 — Point-in-Time Knowledge Discipline:** WHEN a caller queries `AdjustedBar`, `Security`, or features for `as_of`, the Data Service shall exclude records with `knowledge_ts` after `as_of`.
- **INV-3 — Fail-Closed API Security:** IF a request hits a non-health `prod` route without credentials outside `READ_ONLY_DEMO` GET routes, THEN FastAPI shall return `401`.
- **INV-4 — No Dynamic SQL DDL/DML Routes:** FastAPI shall expose zero routes that construct or execute dynamic SQL DDL or table-altering DML from user input.
- **INV-5 — Explicit Solver Diagnostics:** IF `cvxpy` returns a non-optimal status, THEN the Portfolio Service shall record and return that raw status on `OptimizationRun` without weights.
- **INV-6 — Verification Gate Floor:** IF `OKR-3` Passable or `OKR-4` Passable fails, THEN GitHub Actions CI shall block deployment.
- **INV-7 — Read-Only Demo Guard:** WHILE `READ_ONLY_DEMO` is active, FastAPI shall reject non-health mutation requests with `403 Forbidden`.

## Shared nouns and seams

| Noun | Definition | Major States | System of Record |
|---|---|---|---|
| **Security** | Tradable ticker and corporate identifier | `active`, `delisted`, `merged` | `PostgreSQL` (`universe`) |
| **AdjustedBar** | Daily OHLCV bar corrected for splits and dividends | `raw`, `adjusted`, `quarantined` | `TimescaleDB` (`marketdata`) |
| **PortfolioHoldings** | User-imported or saved asset weights/quantities | `draft`, `validated`, `archived` | `PostgreSQL` (`portfolio`) |
| **OptimizationRun** | Parameterized `cvxpy` solve with objective, constraints, and status | `pending`, `optimal`, `infeasible`, `solver_error` | `PostgreSQL` (`portfolio`) |
| **BacktestRun** | Point-in-time strategy simulation with NAV cost ledger | `queued`, `running`, `completed`, `failed` | `PostgreSQL` (`strategy`) |
| **RiskTearsheet** | Exportable VaR/CVaR, attribution, and drawdown artifact | `generated`, `exported` | `PostgreSQL` / JSON-HTML export |

```mermaid
erDiagram
    Security ||--o{ AdjustedBar : "prices"
    PortfolioHoldings }o--|{ Security : "holds"
    PortfolioHoldings ||--o{ OptimizationRun : "optimizes"
    OptimizationRun ||--o| RiskTearsheet : "produces"
    BacktestRun }o--|{ Security : "simulates"
    BacktestRun ||--o| RiskTearsheet : "produces"
```

### External Seams

| External System | Data Crossing Seam | Direction | Owner |
|---|---|---|---|
| **Yahoo Finance (`yfinance`)** | Unauthenticated historical OHLCV + split/dividend events | Inbound | External (Zero-key default) |
| **Polygon / Alpaca / FRED** | Optional user-keyed historical bars and macro risk-free/factor series | Inbound | External (User API keys) |
| **Local Portfolio CSV/JSON** | Ticker, quantity/weight, and cost-basis rows uploaded by analyst | Inbound | Solo Analyst |
| **Caddy Reverse Proxy** | TLS termination, `X-Forwarded-For` headers, and `/api/*` routing | Bidirectional | Self-Hosted Operator (`E05`) |

```mermaid
flowchart LR
    YF["Yahoo Finance (Zero-Key Default)"] -->|"OHLCV + Actions"| API["FastAPI + Workers"]
    OPT["Polygon / Alpaca / FRED (Optional Keys)"] -->|"Bars + Macro"| API
    CSV["Analyst CSV / JSON Upload"] -->|"Holdings"| WEB["Next.js 16 Terminal"]
    WEB <-->|"HS256 BFF Proxy + JSON"| API
    API <-->|"SQL / Time-Series"| DB["PostgreSQL + TimescaleDB"]
    API -->|"Export Tearsheet"| OUT["JSON / HTML Report"]
```

## Capabilities Matrix

| ID | Capability | Owning Epics | OKRs Moved |
|---|---|---|---|
| **CAP-1** | Hardened API Auth, Contracts, Pruned Monorepo & Full CI | `E01` | `OKR-1`, `OKR-3`, `OKR-4`, `OKR-6` |
| **CAP-2** | Zero-Key PIT Market Data Ingestion, Corporate Adjustments & Universe Queries | `E02` | `OKR-1`, `OKR-4`, `OKR-5` |
| **CAP-3** | Portfolio CSV Import, `cvxpy` Optimization Studio & Factor/Tail Risk Tearsheets | `E03` | `OKR-1`, `OKR-2`, `OKR-4`, `OKR-5` |
| **CAP-4** | Cost-Honest Strategy Backtest Lab & Chronological HMM Regime Analysis | `E04` | `OKR-4`, `OKR-5` |
| **CAP-5** | Single-Command Self-Hosted Compose Deployment & Read-Only Demo Mode | `E05` | `OKR-1`, `OKR-6` |

## Epic map

**First epic to execute:** `E01` (Security, Contracts, Pruning & Truthful CI), because every downstream epic depends on working `libs/contracts`, authenticated API boundaries, a slim container build, and truthful Python + Web CI before exposing portfolio or backtest routes.
**Highest-uncertainty epic:** `E03` (Portfolio & `cvxpy` Risk Studio), because it tests the core product hypothesis—whether private CSV import plus visual `cvxpy` solver diagnostics and factor attribution feels meaningfully better than notebooks or `Testfol.io`.

### E01: Stage 0 — Security, Contracts, Pruning & Truthful CI
- **Capabilities owned:** `CAP-1`
- **Delivers:** Authenticated API routes, fixed `libs/contracts` runtime models, ~60% dead-code/CUDA pruning, and full Python + Web CI gating deployment—for the solo operator and engineering evaluators.
- **Outcome check:** Retained unit tests (with `E02`–`E04` math/PIT regressions explicitly marked until their epics close) and `apps/web` `vitest`/`eslint`/`tsc`/`next build` pass in CI, `0` dynamic SQL DDL/DML routes remain, and `apps/api` builds without CUDA `torch`.
- **OKRs moved:** `OKR-1`, `OKR-3`, `OKR-4`, `OKR-6`
- **Needs from other epics:** None (foundation epic).
- *Saved for this epic:* Remove `libs/recommender`, `/hitl`, `/approve`, `WorkflowOrchestrator`, `TopicModeler`, `StreamingWorker`/`OutboxRelay`, 8 dead web routes, `celery` dep, `graphify-out/`, and `TYPE_CHECKING` runtime bugs in `libs/contracts`; fix `ProxyHeadersMiddleware` order, `public_paths` slash boundaries, HS256 BFF proxy auth, and `PriceChart` v4 APIs.

### E02: Zero-Key PIT Market Data & Universe Foundation
- **Capabilities owned:** `CAP-2`
- **Delivers:** Accurate proportional split/dividend bar adjustments, point-in-time `universe.members()`, fixed `features` retrieval, and automatic Yahoo Finance sample basket seeding on startup—for the solo analyst.
- **Outcome check:** `make dev` / `docker compose up` seeds a multi-year sample basket with zero API keys, passes `E02` PIT/adjustment integration tests in CI, and renders Data Health gap/lineage diagnostics with `0` runtime errors.
- **OKRs moved:** `OKR-1`, `OKR-4`, `OKR-5`
- **Needs from other epics:** `E01` (working contracts and API auth).
- *Saved for this epic:* Fix `adjustments.py` geometric/proportional dividend adjustment and `vwap` scaling, fix `features/retrieval.py` table naming and `factors.py` SQL/adjusted-bar reads, and fix `universe.members()` revision leakage.

### E03: Portfolio & `cvxpy` Risk Studio (Core Product Wedge)
- **Capabilities owned:** `CAP-3`
- **Delivers:** Private CSV/JSON portfolio import, working `apps/api` portfolio/risk endpoints, interactive `cvxpy` optimizer (`MVO`, `Black-Litterman`, `CVaR`, `HRP`, `ERC`) with explicit solver diagnostics, fixed factor attribution & VaR scale, and tearsheet export in Next.js.
- **Outcome check:** Importing a 50-asset, 5-year daily CSV yields VaR/CVaR, FF5+MOM/Brinson attribution, and an interactive `cvxpy` efficient-frontier solve in `<= 5 s`, passes `E03` API/E2E tests in CI, and surfaces explicit solver status when over-constrained.
- **OKRs moved:** `OKR-1`, `OKR-2`, `OKR-4`, `OKR-5`
- **Needs from other epics:** `E01` (auth/contracts/web shell), `E02` (adjusted bars & PIT universe).
- *Saved for this epic:* Fix `run_factor_attribution()` zeroed `_estimate_asset_betas()`, fix VaR percent vs. fraction 100x mismatch, and test solver fallbacks (`CLARABEL` vs. `SCS`/`ECOS`) on cardinality/turnover constraints.

### E04: Cost-Honest Strategy Backtest & Regime Lab
- **Capabilities owned:** `CAP-4`
- **Delivers:** Reconciled vectorized/event-driven backtesting with portfolio-NAV transaction cost scaling, fixed `Momentum12_1`, accurate PSR/DSR metrics, chronological HMM regimes, and interactive Next.js Backtest Lab comparison views.
- **Outcome check:** Running a multi-asset momentum or regime-filtered strategy reconciles costs against NAV within `1e-6`, passes `E04` regression tests in CI, and renders walk-forward equity, drawdown, and PSR/DSR metrics in the web UI.
- **OKRs moved:** `OKR-4`, `OKR-5`
- **Needs from other epics:** `E01` (CI/contracts), `E02` (clean PIT bars/features).
- *Saved for this epic:* Fix `VectorizedEngine._compute_day_return` (`1/|weight|` vs NAV cost scaling), fix `Momentum12_1.generate_targets()` and `on_bar()` stubs, fix `metrics.py` `sqrt(252)` PSR/DSR inflation & double kurtosis subtraction, and fix `libs/regime` chronological ordering and `low_vol_60d` sign inversion.

### E05: Single-Command Self-Hosted Ops & Read-Only Demo
- **Capabilities owned:** `CAP-5`
- **Delivers:** Production-ready single-VPS Docker Compose + Caddy stack, encrypted database backup/restore verification, and an optional `READ_ONLY_DEMO` public mode—for solo VPS operators and hiring reviewers.
- **Outcome check:** Fresh VPS deployment boots via `docker compose up` with automatic migrations, HTTPS via Caddy, working `/api/auth/*` routing, verified `pg_restore` backup drill, and enforced `403` on mutations under `READ_ONLY_DEMO`.
- **OKRs moved:** `OKR-1`, `OKR-6`
- **Needs from other epics:** `E01`–`E03` (minimal demo surface); optionally `E04`.
- *Saved for this epic:* Fix `compose.prod.yml` `ASTRAEUS_ENV` enum mismatch, add `--env-file`, `alembic upgrade head`, `Caddyfile` `handle_path` stripping, and encrypted `backup-db.sh` + `pg_restore` runbook; drop unused `Redis`/`pgvector` services from core Compose unless `arch-spine` retains `Redis` for rate-limiting.

## Deferred decisions and risks

### Open Questions (`OQ-N`)

| ID | Question / Decision Deferred | Owner | Needed By |
|---|---|---|---|
| **OQ-1** | Should optional single-call EDGAR/RSS research briefs (`--profile ai`) be built after `E05`, or permanently dropped from Astraeus? | Founder + John (`bmad-agent-pm`) | Post-`E05` retrospective |
| **OQ-2** | Should real-time WebSocket streaming (`StreamingWorker`) remain archived or return as a separate optional daemon? | Founder + Winston (`bmad-agent-architect`) | Post-`E05` |
| **OQ-3** | Will solo quants adopt `docker compose up` (`FastAPI + Next.js + TimescaleDB`) for private `cvxpy` analysis, or should `libs/portfolio` also be packaged as a standalone `uv`/`marimo` CLI? | Founder + John (`bmad-agent-pm`) | After `E03` user feedback |
| **OQ-4** | Should `READ_ONLY_DEMO` run against a pre-seeded `PostgreSQL + TimescaleDB` snapshot on a ~$30/mo Hetzner VPS or a lighter static-demo export? | Founder + Winston (`bmad-agent-architect`) | Before `E05` inception |
| **OQ-5** | Which default `cvxpy` open-source solver (`CLARABEL` vs. `HIGHS` vs. `SCS`) gives the best convergence on cardinality/CVaR constraints without commercial MOSEK? | Amelia (`bmad-agent-dev`) | During `E03` inception |

### Initiative Risks
- **Heavy-Stack Friction Risk:** Solo quants may bounce off Docker + Postgres + Next.js setup if cold-start fails or takes >5 minutes. *Mitigation:* Enforce `OKR-1` (`<= 5 min` single-command startup with automatic Yahoo seed) and keep `libs/portfolio` usable as a clean Python library.
- **Data Adapter Maintenance Rot:** Yahoo Finance (`yfinance`) and free scraping endpoints break periodically upstream. *Mitigation:* Isolate external adapters behind `DataLineage`/`DLQ` (`E02`) and support local CSV/Parquet import (`E03`) so core risk/optimization works offline.
- **Scope Creep Back into AI/Trading:** Adding LLM agents or broker hooks destroys solo maintainability. *Mitigation:* Enforce `INV-1` (strict analysis-only) and park AI briefs in `Later` (`OQ-1`).

## Assumptions

Because this PRD was authored autonomously per founder instruction, the following judgment calls are recorded for your direct confirmation or adjustment:

1. **Initiative Altitude & Wedge (`Problem`, `Scope`, `E03`):** Selected an **Initiative PRD** prioritizing **`E01` (Stabilization/Pruning) -> `E02` (PIT Data) -> `E03` (`Portfolio & cvxpy Risk Studio` as first product wedge)**, deferring AI/NLP briefs to `Later` based on [research-solo-quant-workbench-niche.md](../research-solo-quant-workbench-niche/research-solo-quant-workbench-niche.md).
2. **OKR Target Bands (`OKR-1`–`OKR-6`):** Numerical thresholds (`<= 5 min` startup, `<= 5 s` solve+render, `<= 800 MB` core API image, `1e-6` fixture parity) are proposed engineering benchmarks for solo-VPS and laptop performance; adjust any target band before `E01` inception.
3. **Dual Deployment Support (`E05`, `INV-7`, `OQ-4`):** Included `READ_ONLY_DEMO` mode in `E05` (with `INV-7` blocking mutations with `403`) to satisfy the dual "Career/Resume Hero Project" goal from [strategic-evolution-baseline.md](../../../docs/strategic-evolution-baseline.md) without weakening `INV-3`.
4. **Module Consolidation Boundary (`Delta`, `E01`):** Kept consolidation from 19 libraries toward ~7 cohesive packages as an architectural detail to refine with Winston (`bmad-agent-architect`) during `E01`–`E02` `arch-spine` design rather than freezing package names in this PRD.
