---
type: epic
title: "Cost-Honest Strategy Backtest & Regime Lab"
parent: initiative-astraeus-v1
covers:
  - CAP-4
okrs:
  - OKR-4
  - OKR-5
invariants:
  - INV-1
  - INV-2
sources:
  - _bmad-output/initiative-astraeus-v1/initiative-astraeus-v1.md
  - _bmad-output/initiative-astraeus-v1/prd-astraeus-v1/prd-astraeus-v1.md
  - docs/strategic-evolution-baseline.md
companions: []
after:
  - epic-stage0-security-pruning-ci
  - epic-pit-marketdata-universe
refined: false
risk: medium
---

# Cost-Honest Strategy Backtest & Regime Lab

## Description

Consuming `E01` contracts/CI and `E02` PIT adjusted bars/features, fix `VectorizedEngine` portfolio-NAV transaction cost scaling, `Momentum12_1`, PSR/DSR statistics, and chronological HMM regime detection, and wire interactive Backtest Lab API routes and Next.js comparison views.

## Outcome

An analyst runs multi-asset backtests with walk-forward splits, NAV-reconciled transaction costs, accurate PSR/DSR metrics, and chronological HMM regimes matching reference fixtures within `1e-6` (`OKR-5`, `INV-2`).

## OKRs

| ID | Measure | Baseline | Passable | Good | Excellent | How Measured | Owning Stories |
| --- | --- | --- | --- | --- | --- | --- | --- |
| OKR-4 | Automated CI execution across retained Python suite and Next.js web app | `238/940` Python tests; `0%` Web checks | `100%` retained unit tests + `tsc` + `next build` pass | Full retained Python unit+integration + `vitest` + Playwright smoke pass | Coverage `>= 80%` on `quant`/`portfolio` + property checks | GitHub Actions workflow gate before deploy | Unrefined |
| OKR-5 | Quantitative math & PIT parity against reference fixtures | Known defects in betas, VaR 100x, NAV costs, HMM order, adjustments | `0` P0 math/PIT defects across regression suite | All `5` fixed subsystems match analytical/reference fixtures within `1e-6` | Property-based invariants verified across 10k randomized histories | `pytest` numerical & PIT regression suite per PR | Unrefined |

## Invariants

- **INV-1 — Strict Analysis-Only Boundary:** FastAPI and Next.js shall reject order submission, broker credential storage, and live or paper trade routing across all routes.
- **INV-2 — Point-in-Time Knowledge Discipline:** WHEN a caller queries `AdjustedBar`, `Security`, or features for `as_of`, the Data Service shall exclude records with `knowledge_ts` after `as_of`.

## Done when

- `VectorizedEngine` cost scaling, `Momentum12_1`, PSR/DSR `metrics.py`, and chronological `libs/regime` HMM/labels reconcile with analytical fixtures within `1e-6` (`OKR-5` Good).
- Backtest Lab API + Next.js views render walk-forward equity, drawdowns, turnover costs, and regime overlays and pass CI tests (`OKR-4` Good).

## Boundaries

- Non-goal: Live/paper broker execution (`INV-1`) or real-time intraday tick streaming (`OQ-2`).
- Non-goal: `RiskTearsheet` export schema and portfolio optimization routes (owned by `E03`, avoiding cross-epic coupling between `E03` and `E04`).

## References

- parent — `_bmad-output/initiative-astraeus-v1/initiative-astraeus-v1.md`, section Capabilities
- prd — `_bmad-output/initiative-astraeus-v1/prd-astraeus-v1/prd-astraeus-v1.md`, section Epic map (`E04`)
- baseline — `docs/strategic-evolution-baseline.md`, section 3.B.3

## Notes

- Saved from PRD (`E04`): Fix `VectorizedEngine._compute_day_return` (`1/|weight|` vs NAV cost scaling), fix `Momentum12_1.generate_targets()` and `on_bar()` stubs, fix `metrics.py` `sqrt(252)` PSR/DSR inflation & double kurtosis subtraction, and fix `libs/regime` chronological ordering and `low_vol_60d` sign inversion.
