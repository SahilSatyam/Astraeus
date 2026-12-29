# Domain Model

Status tags are defined in [architecture-overview.md](architecture-overview.md). Every pillar shares a single bitemporal, auditable domain vocabulary (`INV-2`, `INV-5`, `INV-8`).

## Shared Nouns

| Noun | Definition | States | Owner | Status |
|---|---|---|---|---|
| `Security` | Tradable identifier with bitemporal revisions | `active`, `delisted`, `merged` | `astraeus_universe` (`security_master`, `security_alias`, `universe`) | `[Current / Live]` schema; PIT fixes `(Planned — M1)` |
| `AdjustedBar` | Daily OHLCV corrected geometrically for splits/dividends | `raw`, `adjusted`, `quarantined` | `astraeus_marketdata` (`market_bars_raw`, `market_bars_adjusted`, `corporate_actions`) | `[Current / Live]` schema; geometric adj `(Planned — M1)` |
| `PortfolioHoldings` | Imported or saved weights/quantities | `draft`, `validated`, `archived` | `astraeus_portfolio` | `(Planned — M1)` |
| `OptimizationRun` | Parameterized `cvxpy` solve with objective, constraints, duals, raw status | `pending`, `optimal`, `infeasible`, `unbounded`, `solver_error` | `astraeus_portfolio` | `(Planned — M1)` |
| `RiskTearsheet` | Exportable VaR/CVaR, stress, attribution, constraint-diagnostic report | `generated`, `exported` | `astraeus_portfolio` | `(Planned — M1)`; report builders in `reporting/` |
| `BacktestRun` | PIT strategy simulation with NAV cost ledger & PSR/DSR | `queued`, `running`, `completed`, `failed` | `astraeus_strategy` | `(Planned — M2)` |
| `RegimeSnapshot` | Chronological HMM state posterior & volatility/macro label | `fitted`, `predicted` | `astraeus_regime` | `(Planned — M2)` |
| `FilingDocument` | SEC EDGAR 10-K/10-Q/8-K or news item with true filing-date `knowledge_ts` | `ingested`, `cleaned`, `embedded`, `failed` | `astraeus_altdata` / `astraeus_nlp` | `(Planned — M3)` |
| `DocumentChunk` | Token-aware text chunk, `chunk_id`, `tsv` + 768-d `pgvector` embedding, sentiment | `indexed`, `quarantined` | `astraeus_nlp` / `astraeus_rag` | Schema exists; GPU pipeline & join fix `(Planned — M3)` |
| `AgentRun` | Persisted LangGraph research execution with checkpoint thread, cost, and final brief | `running`, `completed`, `refused`, `budget_exceeded`, `failed` | `astraeus_agent_runtime` | Legacy schema; LangGraph rebuild `(Planned — M4)` |
| `AgentStep` | Single graph node execution, tool call args/output ref, tokens, latency, citations | `ok`, `tool_error`, `blocked_injection` | `astraeus_agent_runtime` | `(Planned — M4)` |

Existing portfolio-era tables from migration `202605291500_phase4_portfolio_risk` (`target_portfolios`, `portfolio_weights`, `risk_reports`, `risk_rejections`, `attribution_runs`, `task_runs`) will be reconciled (reused or replaced) in M1, alongside deduplicating `instruments` vs `security_master`.

## Entity Relationships

```mermaid
erDiagram
    Security ||--o{ AdjustedBar : "prices"
    Security ||--o{ CorporateAction : "has"
    Security ||--o{ FilingDocument : "files"
    FilingDocument ||--|{ DocumentChunk : "chunks"
    PortfolioHoldings }o--|{ Security : "holds"
    PortfolioHoldings ||--o{ OptimizationRun : "optimizes"
    OptimizationRun ||--o| RiskTearsheet : "produces"
    BacktestRun }o--|{ Security : "simulates"
    BacktestRun ||--o| RegimeSnapshot : "conditions_on"
    BacktestRun ||--o| RiskTearsheet : "produces"
    AgentRun ||--|{ AgentStep : "records"
    AgentStep }o--o{ OptimizationRun : "cites_tool_id"
    AgentStep }o--o{ BacktestRun : "cites_tool_id"
    AgentStep }o--o{ DocumentChunk : "cites_chunk_id"
```

## `OptimizationRun` State Machine `(Planned — M1)`

```mermaid
stateDiagram-v2
    [*] --> pending
    pending --> optimal: "solver returns optimal"
    pending --> infeasible: "solver returns infeasible"
    pending --> unbounded: "objective unbounded"
    pending --> solver_error: "timeout or numerical error"
    optimal --> [*]
    infeasible --> [*]
    unbounded --> [*]
    solver_error --> [*]
```

- **`INV-5`:** Any non-`optimal` state stores and returns the raw `cvxpy` status and **no weights** — never equal-weight or prior-weight fallbacks. `infeasible` runs report active constraint groups and dual/shadow-price sensitivity where defined.

## `AgentRun` State Machine `(Planned — M4)`

```mermaid
stateDiagram-v2
    [*] --> running
    running --> running: "bounded graph step (LangGraph checkpoint)"
    running --> completed: "verifier passes INV-8 citations + math refs"
    running --> refused: "insufficient RAG evidence or infeasible solve"
    running --> budget_exceeded: "step or USD/token cap reached"
    running --> failed: "unrecoverable tool or provider error"
    completed --> [*]
    refused --> [*]
    budget_exceeded --> [*]
    failed --> [*]
```

- **`INV-8`:** A brief transitions to `completed` **only** after the verifier node confirms every numeric claim maps to a persisted tool-call ID and every text claim maps to a retrieved `chunk_id`. Uncited claims trigger bounded retry or `refused`.

## Portfolio Constraint & Stress Vocabulary `[Current / Live in libs/portfolio]`

- **8 constraint modules:** `beta`, `box`, `concentration`, `factor_neutral`, `liquidity`, `sector`, `tracking_error`, `turnover`. Binding-constraint & dual sensitivity reporting: `(Planned — M1)`.
- **4 crisis stress scenarios:** `gfc_2008`, `covid_2020`, `rate_shock`, `flash_crash`.

## Bitemporal Rules (`INV-2`)

- **Market & feature rows:** `event_ts` (bar/feature date) and `knowledge_ts` (ingestion/availability time) in `UTC TIMESTAMPTZ`. Queries with `as_of` exclude `knowledge_ts > as_of`.
- **Documents & filings:** `event_ts` (fiscal period end / publication time) and `knowledge_ts` (SEC filing acceptance timestamp — **never** overwritten with `now()`). PIT RAG queries exclude `knowledge_ts > as_of` so historical backtest briefs never leak future 10-K text.
- Corrections append new rows with a later `knowledge_ts`.

## Pruned / Non-Goals

Entities for `recommendations` / trade approvals (`libs/recommender`, migration `202605311300_phase7_recommender`) and `topics` (BERTopic / `topic_refit`) are `[Pruned / Removed]` and scheduled for deletion in M0.
