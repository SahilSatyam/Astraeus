---
type: epic
title: "Portfolio & cvxpy Risk Studio"
parent: initiative-astraeus-v1
covers:
  - CAP-3
okrs:
  - OKR-1
  - OKR-2
  - OKR-4
  - OKR-5
invariants:
  - INV-1
  - INV-2
  - INV-5
sources:
  - _bmad-output/initiative-astraeus-v1/initiative-astraeus-v1.md
  - _bmad-output/initiative-astraeus-v1/prd-astraeus-v1/prd-astraeus-v1.md
  - docs/strategic-evolution-baseline.md
companions: []
after:
  - epic-stage0-security-pruning-ci
  - epic-pit-marketdata-universe
refined: false
risk: high
---

# Portfolio & cvxpy Risk Studio

## Description

Consuming `E01` auth/BFF/Next.js shell and `E02` adjusted bars/PIT universe, fix `libs/portfolio` factor attribution betas and VaR unit parity, expose FastAPI portfolio/risk routes, and deliver private CSV/JSON holdings import, interactive `cvxpy` optimization (`MVO`, `Black-Litterman`, `CVaR`, `HRP`, `ERC`) with explicit solver diagnostics, and tearsheet export in Next.js.

## Outcome

A solo analyst imports a 50-asset, 5-year daily CSV and receives factor/Brinson attribution, VaR/CVaR tearsheets, and interactive `cvxpy` allocations in `<= 5 s` (`OKR-2`), with explicit raw solver status on infeasible constraints (`INV-5`).

## OKRs

| ID | Measure | Baseline | Passable | Good | Excellent | How Measured | Owning Stories |
| --- | --- | --- | --- | --- | --- | --- | --- |
| OKR-1 | Cold-clone to seeded Data Health & Portfolio Tearsheet time (zero paid keys) | Fails (`404` routes, broken seed) | `<= 10 min` on clean laptop | `<= 5 min` (`make dev` / `compose up`) | `<= 2 min` prebuilt images | Timed CI/fresh-VM smoke script per release | Unrefined |
| OKR-2 | CSV holdings import to solved `cvxpy` allocation + risk tearsheet latency (50 assets, 5y daily) | `0` API portfolio routes | `<= 15 s` with clear solver error on infeasibility | `<= 5 s` end-to-end API + UI render | `<= 2 s` with warm factor covariance | API histogram + E2E timing per PR | Unrefined |
| OKR-4 | Automated CI execution across retained Python suite and Next.js web app | `238/940` Python tests; `0%` Web checks | `100%` retained unit tests + `tsc` + `next build` pass | Full retained Python unit+integration + `vitest` + Playwright smoke pass | Coverage `>= 80%` on `quant`/`portfolio` + property checks | GitHub Actions workflow gate before deploy | Unrefined |
| OKR-5 | Quantitative math & PIT parity against reference fixtures | Known defects in betas, VaR 100x, NAV costs, HMM order, adjustments | `0` P0 math/PIT defects across regression suite | All `5` fixed subsystems match analytical/reference fixtures within `1e-6` | Property-based invariants verified across 10k randomized histories | `pytest` numerical & PIT regression suite per PR | Unrefined |

## Invariants

- **INV-1 — Strict Analysis-Only Boundary:** FastAPI and Next.js shall reject order submission, broker credential storage, and live or paper trade routing across all routes.
- **INV-2 — Point-in-Time Knowledge Discipline:** WHEN a caller queries `AdjustedBar`, `Security`, or features for `as_of`, the Data Service shall exclude records with `knowledge_ts` after `as_of`.
- **INV-5 — Explicit Solver Diagnostics:** IF `cvxpy` returns a non-optimal status, THEN the Portfolio Service shall record and return that raw status on `OptimizationRun` without weights.

## Done when

- Cold-clone startup to Data Health and Portfolio Risk tearsheet (including local CSV import with zero paid keys) completes in `<= 5 min` (`OKR-1` Good).
- Importing a 50-asset, 5-year daily CSV solves `cvxpy` weights, computes FF5+MOM/Brinson attribution and VaR/CVaR, and renders/exports the tearsheet in `<= 5 s` (`OKR-2` Good).
- `run_factor_attribution()` and VaR unit scaling match analytical fixtures within `1e-6` (`OKR-5` Good), and infeasible solves surface explicit solver diagnostics without fabricated weights (`INV-5`).
- End-to-end API + Playwright UI checks pass in CI (`OKR-4` Good).

## Boundaries

- Non-goal: Strategy backtest simulation and HMM regime filtering (`E04`).
- Touch point: Local Portfolio CSV/JSON — analyst-uploaded holdings rows.

## References

- parent — `_bmad-output/initiative-astraeus-v1/initiative-astraeus-v1.md`, section Capabilities
- prd — `_bmad-output/initiative-astraeus-v1/prd-astraeus-v1/prd-astraeus-v1.md`, section Epic map (`E03`)
- baseline — `docs/strategic-evolution-baseline.md`, section 3.A

## Notes

- Saved from PRD (`E03`): Fix `run_factor_attribution()` zeroed `_estimate_asset_betas()`, fix VaR percent vs. fraction 100x mismatch, and test solver fallbacks (`CLARABEL` vs. `SCS`/`ECOS`) on cardinality/turnover constraints.
- Open question: `OQ-5` — Which default `cvxpy` OSS solver (`CLARABEL`, `HIGHS`, or `SCS`) gives the best convergence on cardinality/CVaR constraints? Owner: Amelia (`bmad-agent-dev`), needed during `E03` inception.
