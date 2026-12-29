# Domain Model

Status tags are defined in [architecture-overview.md](architecture-overview.md).

## Shared Nouns

| Noun | Definition | States | Owner | Status |
|------|------------|--------|-------|--------|
| `Security` | Tradable identifier with bitemporal revisions | `active`, `delisted`, `merged` | `astraeus_universe` (tables `security_master`, `security_alias`, `universe`) | `[Current / Live]` schema; PIT query fixes `(Planned — E02)` |
| `AdjustedBar` | Daily OHLCV corrected for splits and dividends | `raw`, `adjusted`, `quarantined` | `astraeus_marketdata` (tables `market_bars_raw`, `market_bars_adjusted`, `corporate_actions`) | `[Current / Live]` schema; proportional adjustment `(Planned — E02)` |
| `PortfolioHoldings` | Imported or saved weights or quantities | `draft`, `validated`, `archived` | `astraeus_portfolio` | `(Planned — E03)`; no table or route yet |
| `OptimizationRun` | One parameterized `cvxpy` solve with objective, constraints, and raw solver status | `pending`, `optimal`, `infeasible`, `solver_error` | `astraeus_portfolio` | `(Planned — E03)` |
| `RiskTearsheet` | Exportable VaR/CVaR, stress, attribution, and constraint-diagnostic artifact | `generated`, `exported` | `astraeus_portfolio` | `(Planned — E03)`; report builders exist in `reporting/` |
| `BacktestRun` | Point-in-time strategy simulation with a NAV cost ledger | `queued`, `running`, `completed`, `failed` | `astraeus_strategy` | `[Deferred Post-v1]` (E04) |

Existing portfolio-era tables from migration `202605291500_phase4_portfolio_risk` (`target_portfolios`, `portfolio_weights`, `risk_reports`, `risk_rejections`, `attribution_runs`, `task_runs`) were designed for a daily pipeline. E03 decides whether to reuse or replace them (deferred decision in the architecture spine).

## Entity Relationships

```mermaid
erDiagram
    Security ||--o{ AdjustedBar : "prices"
    Security ||--o{ CorporateAction : "has"
    PortfolioHoldings }o--|{ Security : "holds"
    PortfolioHoldings ||--o{ OptimizationRun : "optimizes"
    OptimizationRun ||--o| RiskTearsheet : "produces"
    BacktestRun }o--|{ Security : "simulates"
    BacktestRun ||--o| RiskTearsheet : "produces"
```

`BacktestRun` and its edges are `[Deferred Post-v1]`.

## `OptimizationRun` State Machine (Planned — E03)

```mermaid
stateDiagram-v2
    [*] --> pending
    pending --> optimal: "solver returns optimal"
    pending --> infeasible: "solver returns infeasible"
    pending --> solver_error: "unbounded, timeout, or solver error"
    optimal --> [*]
    infeasible --> [*]
    solver_error --> [*]
```

`INV-5`: for any non-`optimal` state the service stores and returns the raw `cvxpy` status and **no weights**. It never substitutes equal-weight or prior-weight fallbacks. `infeasible` runs should also return which constraint groups were active, so the user can relax them.

## Constraint Vocabulary `[Current / Live in libs/portfolio]`

`beta`, `box`, `concentration`, `factor_neutral`, `liquidity`, `sector`, `tracking_error`, `turnover`. The studio exposes these as interactive controls. Binding-constraint and dual (shadow-price) sensitivity reporting is `(Planned — E03)` and is not implemented in the library today.

## Stress Scenarios `[Current / Live in libs/portfolio]`

`gfc_2008`, `covid_2020`, `rate_shock`, `flash_crash`.

## Bitemporal Rules (`INV-2`)

- Market and feature tables carry two timestamps in UTC `TIMESTAMPTZ`: `event_ts` (when the fact occurred) and `knowledge_ts` (when the system learned it).
- Any query with an `as_of` excludes rows where `knowledge_ts > as_of`.
- Corrections are new rows with a later `knowledge_ts`. Rows are not updated in place.
- `market_bars_raw` and `market_bars_adjusted` are TimescaleDB hypertables on `ts`.
- Known defects `(Planned — E02)`: `universe.members()` leaks delisted symbols across revisions, `adjustments.py` uses arithmetic dividend subtraction and leaves `vwap` unadjusted, and `features` retrieval resolves wrong table names.

## Identifiers

`astraeus_domain` provides `Symbol` and other identifier types (`ids.py`) and shared exceptions (`exceptions.py`).

## Pruned / Non-Goals

Entities for documents, chunks, embeddings, entity mentions, topics, agent runs, and recommendations belong to pruned modules. Their tables still exist in migrations `202605291600`, `202605311200`, and `202605311300` until a cleanup migration lands in E01 Story 3. Do not model new features on them.
