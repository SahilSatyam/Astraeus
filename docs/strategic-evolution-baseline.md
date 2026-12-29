# Astraeus — Strategic Evolution & Technical Baseline

> **Historical document.** This is the 2026-12-05 pre-discovery audit baseline. Its findings describe `main` as of that date, and several have since been fixed (E01 Stories 1 and 2 are merged). Its target architecture is superseded by [ADR-0002](adr/0002-cvxpy-constraint-stress-studio-pivot.md) and `_bmad-output/initiative-astraeus-v1/arch-spine-astraeus-v1/arch-spine-astraeus-v1.md`. Do not treat it as current state.

> **Date:** 2026-12-05  
> **Owner:** SahilSatyam (`company/founder.md`)  
> **Status:** Finalized Strategic Baseline (Pre-Discovery for Product/UX Wedge)  
> **Scope Note:** Captures finalized scope decisions, verified codebase audit findings (read-only inspection; no code modified yet), pruning targets, and open questions requiring specialist discovery before Stage 2+ feature development.

---

## 1. Finalized Product & Strategic Decisions

| Dimension | Finalized Decision (2026-12-05) | Source / Rationale |
|---|---|---|
| **Trading Scope** | **Strictly analysis-only.** Zero live/paper order execution, OMS, or broker integrations. | `company/decisions/2026-12-05-analysis-only-scope.md` |
| **Product & Distribution Model** | **Open-source, self-hosted solo workbench.** Designed for solo developers and independent quant analysts to `git clone` and run locally or on a personal VPS. **Not** a multi-tenant hosted SaaS. | Founder clarification (2026-12-05) |
| **Dual Success Goal** | 1. **Real Solo Utility:** Fast local setup, zero required paid keys on first run, local/CSV portfolio import, mathematically trustworthy analytics.<br>2. **Hero Resume Project:** Production-grade full-stack & quant systems engineering (real CI, unmocked tests, clean security, truthful docs, optional hosted read-only demo). | `company/founder.md` + Founder clarification (2026-12-05) |
| **Explicit Non-Goals** | Multi-tenancy, signup/OAuth funnels, Stripe billing, shared-tenant LLM quotas, live/paper trading, Kubernetes/Kafka/Redpanda, and opaque "AI trade recommendations" (`libs/recommender` / `/approve`). | Scope alignment (2026-12-05) |

---

## 2. Core Product Identity (Target State)

Astraeus evolves into a **Deterministic-First Quantitative Research & Portfolio Workbench** bridging Python quant libraries and a cohesive self-hosted visual terminal:

1. **PIT Market Data & Universe Explorer:** Clean split/dividend-adjusted bars, corporate action integrity, gap monitoring, and bitemporal universe tracking (`yfinance` zero-key default + optional Polygon/Alpaca/FRED).
2. **Cost-Honest Strategy Backtest Lab:** Vectorized (and reconciled event-driven) simulation with realistic transaction cost scaling, walk-forward / purged CV, and accurate PSR/DSR metrics.
3. **Portfolio Construction & Risk Studio:** Built directly on `libs/portfolio` (`MVO`, `Black-Litterman`, `CVaR`, `HRP`, `ERC`, Ledoit-Wolf shrinkage, t-copula VaR/CVaR, stress tests, Brinson-Fachler, FF5+MOM attribution) with CSV/JSON holdings import and tearsheet export.
4. **Optional Evidence-Grounded Research Briefs (Gated on Stage 2):** Strictly optional (`--profile ai` / `uv extra`), using user-supplied LLM keys for single-call filing/news synthesis with mandatory `chunk_id` provenance—never multi-agent theater.

---

## 3. Verified Codebase & Technical Audit Baseline (2026-12-05)

All findings below are **verified facts** from direct read-only inspection and test/lint tool runs across the 3 apps (`api`, `workers`, `web`) and 19 libraries (`libs/`).

### A. Crown Jewels Worth Keeping
- **`libs/portfolio` (528 passing unit/property tests):** Real `cvxpy` convex optimization (`MVO`, `Black-Litterman`, `CVaR` LP, `ERC`, `HRP`), Ledoit-Wolf/factor covariance, historical/parametric/t-copula VaR/CVaR, Ward clustering, Brinson-Fachler, and FF5+MOM OLS with Newey-West HAC. *(Caveats: `DailyPipelineOrchestrator` is unwired in-memory; `run_factor_attribution()` calls a zeroed `_estimate_asset_betas()`; VaR percent vs. threshold fraction has a 100x scale mismatch; `apps/api` exposes zero portfolio routes.)*
- **`libs/marketdata`:** Transactional ingestion (`run_ingestion`), SHA-256 payload hashing, `DataLineage`, `DLQ`, `exchange_calendars` gap detection, and 5 historical adapters. *(Caveat: `adjustments.py` uses arithmetic dividend subtraction and leaves `vwap` unadjusted.)*
- **Bitemporal PIT Schema Design:** `event_ts` / `knowledge_ts` schema across `libs/universe` and `libs/features` (sound pattern, currently broken at query time).
- **`libs/nlp` & `guardrails.py`:** Deterministic cleaner/chunker/FinBERT/BGE wrappers and `<untrusted_data>` XML prompt sandboxing.

### B. Critical Defects & Launch Blockers
1. **Frontend (`apps/web`) ~20% Functional:**
   - All 10 sidebar/home/command-palette links return `404` due to Next.js route-group URL mismatches (`/research/*`, `/quant/*`, `/portfolio/*`, `/recommendations/*`).
   - 8 of 12 routes are static placeholder shells; the 3 wired pages fail at runtime (`data-health` throws `TypeError` on schema drift; `copilot` calls missing `/agents/runs/{id}/stream`; BFF `/api/proxy/[...path]` sends unsigned JSON instead of HS256 JWT and is bypassed by `http://localhost:8000` default).
   - `npm test` crashes (missing `vite`), `npm run lint` crashes (`eslint` 10 / `typescript` 7 conflict), `PriceChart` calls removed `lightweight-charts` v4 APIs, and `StatusBar` shows permanently `"Disconnected"`.
2. **API, Auth & Contracts (`apps/api`, `libs/contracts`, `libs/auth`):**
   - 27 of 32 non-health routes have zero auth/RBAC; `POST /features/register` and `POST /features/{name}/backfill` permit unauthenticated SQL DDL/DML execution.
   - All 7 market-data/signal contracts in `libs/contracts` fail at runtime (`PydanticUserError`) because `datetime`/`date`/`Decimal` sit inside `if TYPE_CHECKING:`.
   - `POST /agents/runs` discards ephemeral in-memory runs while `GET /agents/runs/{id}` queries Postgres and always 404s; `/hitl` uses an isolated in-memory singleton.
   - `RateLimitMiddleware` runs *before* `ProxyHeadersMiddleware` (bucketing all proxied traffic under Caddy's IP); `AuthSettings.public_paths` uses naive prefix matching without slash boundaries.
3. **Quant & Workers (`libs/features`, `libs/regime`, `libs/strategy`, `apps/workers`, `scripts/`):**
   - `PipelineOrchestrator`, `DailyPipelineOrchestrator`, `VectorizedEngine`, `EventDrivenEngine`, `RegimeDetector`, and `EnsembleEngine` have **0 production call sites**.
   - 3 of 4 worker entrypoints (`altdata_ingest.py`, `nlp_worker.py`, `topic_refit.py`) crash on `ImportError` (`create_async_session_factory` does not exist in `astraeus_db.engine`), omit required deps in `apps/workers/pyproject.toml`, and pass Alpaca keys to `praw.Reddit`.
   - `features/retrieval.py` resolves `feature_{name}` instead of `feature_{group}_{name}`; `factors.py` uses invalid Postgres `WHERE event_ts <= :as_of` in the same `SELECT` block, reads unadjusted `market_bars_raw`, and queries non-existent `feature_fundamentals_*` tables.
   - `libs/regime` fits HMM observations newest-to-oldest, passes length-1 arrays at inference (ignoring `transmat_`), and sorts labels on sign-flipped `low_vol_60d` (inverting `risk_on` and `vol_spike`).
   - `Momentum12_1.generate_targets()` always returns `{}`; all 5 strategies implement `on_bar()` as `return []`; `VectorizedEngine._compute_day_return` divides costs by position notional (`1/|weight|`) instead of portfolio NAV; `metrics.py` inflates PSR/DSR by `sqrt(252)` and double-subtracts kurtosis.
   - `universe.members()` leaks delisted symbols across revisions; `instruments` duplicates `security_master`; `scripts/backtest.py` is a print-only stub; `scripts/dr-verify-backtest.py` queries non-existent `market_data.ohlcv_daily`.
4. **AI / RAG (`libs/rag`, `libs/altdata`, `libs/agent_runtime`):**
   - `HybridRetriever._bm25_search` compares `dc.doc_id` to `em.chunk_id` (0 rows on ticker queries) and `embedder=None` disables vector search at every call site.
   - `nlp_worker.py` never inserts `entity_mention` rows and overwrites PIT `available_at` with `now()`.
   - `EdgarAdapter` stores only 4 metadata header lines (never downloads filing text).
   - 18 of 23 registered agent tools are empty stubs; `WorkflowOrchestrator` runs a plain Python loop (no LangGraph despite docstrings); `step_id` mismatch keeps `total_cost_usd` at `0.0` (disabling budget caps); `PromptRegistry` ignores `prompts/*.yaml` and Postgres.
5. **CI/CD, Dependencies & Production Ops:**
   - `pytest --collect-only` finds **940** tests, but CI runs only `238` (`-m unit`), silently skips `702` unmarked tests, runs `0` integration tests (`|| [ $? -eq 5 ]`), and runs `0%` of `apps/web` checks.
   - `mypy` disables `strict` and 19 error codes across 14 of 21 packages (`pyproject.toml`).
   - `apps/api` pulls multi-GB Linux NVIDIA CUDA `torch 2.12.0` wheels via `astraeus-rag` -> `astraeus-nlp`; Dockerfiles pin broken `uv:0.6.0` and lack a root `.dockerignore`.
   - `compose.prod.yml` sets `ASTRAEUS_ENV: production` (rejected by `Environment` enum), omits `--env-file`, omits `alembic upgrade head` & `minio-init`, uses `timescale/timescaledb:2.15.0-pg16` (missing `pgvector`), and leaves Redis unauthenticated. `Caddyfile` hijacks `/api/auth/*` to FastAPI and omits `handle_path` stripping.
   - `scripts/backup-db.sh` creates unencrypted dumps (contradicting `SECURITY.md`) and `docs/runbooks.md` documents `psql` instead of `pg_restore`.
   - `README.md` presents unverified benchmarks (`1.82/1.47 Sharpe`, `0.62 RAG precision on 500 EDGAR filings`, `~50 concurrent users`) as `"Live"`.

---

## 4. Agreed Pruning & Target Architecture Direction

### Aggressive Pruning (~60% Scope Reduction)
- **Remove from codebase:**
  - `libs/recommender`, `apps/api/routes/recommender.py`, `apps/api/routes/hitl.py`, `apps/web/src/app/(recommendations)/approve`
  - 6-agent `WorkflowOrchestrator`, 18 stub tools, fake `PromptRegistry` lifecycle, and regex evals in `libs/agent_runtime`
  - `TopicModeler` / `apps/workers/topic_refit.py` (BERTopic/UMAP/HDBSCAN) and unused `CrossEncoderReranker`
  - `StreamingWorker` (5 hardcoded tickers) / `OutboxRelay` spin-loop (defer real-time streaming until needed)
  - 8 empty placeholder UI routes in `apps/web`, unused `celery` dependency in `libs/portfolio`, `graphify-out/` (21 MB untracked artifact), and fabricated claims in `README.md` / stale `docs/api-reference.md`
  - Multi-GB CUDA `torch`/`transformers` from core `apps/api` dependencies (move NLP/RAG behind an optional `ai` extra / Compose profile)
- **Exclude from Docker builds (do not delete active tooling):** Add root `.dockerignore` excluding `.git`, `.venv`, `node_modules`, `graphify-out`, `_bmad`, `_bmad-output`.

### Target Architecture (Clone-to-Insight in < 5 Minutes)
- **Runtime Topology:** Single-VPS / Laptop-friendly Docker Compose (`Next.js 16` + `FastAPI` + `Worker` + `Postgres 16 / TimescaleDB / pgvector` + `Redis` + `Caddy` in prod).
- **Consolidation Target:** Streamline 19 libs down toward ~7 cohesive packages (`core` [config/auth/observability], `types` [contracts/domain], `marketdata` [+universe/entities], `features`, `quant` [strategy/regime/ensemble], `portfolio`, and optional `research` [altdata/nlp/rag/1-call brief]).
- **Auth & Access Model:** Single-operator auth enabled cleanly in `prod` (fixing middleware order + HS256 BFF proxy JWT), optional frictionless local dev mode, and optional `READ_ONLY_DEMO` mode if hosting a public resume demo instance.
- **First-Run UX:** `make dev` / `docker compose up` automatically applies Alembic migrations, seeds a zero-key Yahoo Finance sample basket, and opens directly to working Data Health, Backtest, and Portfolio/Risk views.

---

## 5. Indisputable Immediate Actions (Safe Before Product Discovery)

Regardless of final product/UX wedge adjustments, Stage 0 stabilization is universally required:
1. **Security & Contract Triage:** Lock down all non-health API routes, remove arbitrary SQL execution from `/features/register` & `/backfill`, fix `ProxyHeadersMiddleware` order and `public_paths` slash boundaries, fix `libs/contracts` `TYPE_CHECKING` imports, and fix `compose.prod.yml` + `Caddyfile`.
2. **Truthful CI & Docs:** Make CI execute all 940 Python tests + `apps/web` (`vitest`, `eslint`, `tsc`, `next build`, Playwright smoke); gate `deploy.yml` on CI pass; rewrite `README.md` to match verified capabilities.
3. **Dead-Weight Pruning & Image Diet:** Delete the unbacked execution-era and multi-agent modules listed in Section 4; decouple CUDA `torch` from core `apps/api`.
4. **Core Quant & PIT Fixes:** Fix `adjustments.py`, `universe.members()`, `features/retrieval.py` & `factors.py`, `libs/regime` chronological HMM & labels, `libs/strategy` cost scaling / `Momentum12_1` / PSR-DSR math, and `libs/portfolio` `run_factor_attribution()` & VaR unit parity.

---

## 6. Open Questions & Unvalidated Assumptions (Require Specialist Discovery)

Before building new Stage 2/3 product features or UI workflows, settle these gaps in fresh specialist sessions:

1. **Market & Competitor White Space *(Route to Mary — `/bmad-agent-analyst`)*:**
   - How does a self-hosted `FastAPI + Next.js + cvxpy` workbench differentiate against what solo quants already clone/install (`OpenBB`, `QuantConnect Lean`, `VectorBT`, `Riskfolio-Lib`, `QuantStats`, `PyPortfolioOpt`, `Zipline`)?
2. **Solo-Tool Friction vs. Resume-Hero Stack *(Route to John — `/bmad-agent-pm` or Nadia — `/bmad-founder-agent-advisor`)*:**
   - Solo developers can `pip install` portfolio/backtest libs into Jupyter in 60 seconds. What specific job-to-be-done justifies running `Next.js + FastAPI + TimescaleDB + Redis` locally, and how should the Python library interface vs. web terminal be prioritized?
   - Does the optional 1-call EDGAR RAG brief add genuine differentiation for solo quants, or should AI/NLP be cut from v1 completely?
3. **First-Run & Analyst Workflow UX *(Route to Sally — `/bmad-agent-ux-designer`)*:**
   - Once John settles v1 scope, design the exact `< 5 min` `Clone -> Seed -> CSV Import / Portfolio Tearsheet` user journey.

---

## 7. Backlog Governance Note

- `_bmad-output/` currently contains no active initiative or epic container.
- Once ready to execute, initialize either:
  - A thin **Repo Stabilization & Pruning** epic under `_bmad-output/` immediately for Section 5 work, or
  - A full **Product Initiative** under `_bmad-output/` once Mary and John/Nadia settle Section 6.
