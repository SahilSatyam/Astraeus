---
type: epic
title: "Zero-Key PIT Market Data & Universe Foundation"
parent: initiative-astraeus-v1
covers:
  - CAP-2
okrs:
  - OKR-1
  - OKR-4
  - OKR-5
invariants:
  - INV-2
sources:
  - _bmad-output/initiative-astraeus-v1/initiative-astraeus-v1.md
  - _bmad-output/initiative-astraeus-v1/prd-astraeus-v1/prd-astraeus-v1.md
  - docs/strategic-evolution-baseline.md
companions: []
after:
  - epic-stage0-security-pruning-ci
refined: false
risk: medium
---

# Zero-Key PIT Market Data & Universe Foundation

## Description

Consuming `E01` contracts, API auth, and CI, fix proportional split/dividend bar adjustments (including `vwap`), point-in-time `universe.members()`, and `features` retrieval/factor SQL, and auto-seed a multi-year Yahoo Finance sample basket on startup with zero required paid keys.

## Outcome

A solo analyst runs `make dev` or `docker compose up` with zero API keys, sees a seeded Data Health gap/lineage dashboard without errors (`OKR-1`), and queries point-in-time bars and universe history with `1e-6` fixture parity (`OKR-5`, `INV-2`).

## OKRs

| ID | Measure | Baseline | Passable | Good | Excellent | How Measured | Owning Stories |
| --- | --- | --- | --- | --- | --- | --- | --- |
| OKR-1 | Cold-clone to seeded Data Health & Portfolio Tearsheet time (zero paid keys) | Fails (`404` routes, broken seed) | `<= 10 min` on clean laptop | `<= 5 min` (`make dev` / `compose up`) | `<= 2 min` prebuilt images | Timed CI/fresh-VM smoke script per release | Unrefined |
| OKR-4 | Automated CI execution across retained Python suite and Next.js web app | `238/940` Python tests; `0%` Web checks | `100%` retained unit tests + `tsc` + `next build` pass | Full retained Python unit+integration + `vitest` + Playwright smoke pass | Coverage `>= 80%` on `quant`/`portfolio` + property checks | GitHub Actions workflow gate before deploy | Unrefined |
| OKR-5 | Quantitative math & PIT parity against reference fixtures | Known defects in betas, VaR 100x, NAV costs, HMM order, adjustments | `0` P0 math/PIT defects across regression suite | All `5` fixed subsystems match analytical/reference fixtures within `1e-6` | Property-based invariants verified across 10k randomized histories | `pytest` numerical & PIT regression suite per PR | Unrefined |

## Invariants

- **INV-2 — Point-in-Time Knowledge Discipline:** WHEN a caller queries `AdjustedBar`, `Security`, or features for `as_of`, the Data Service shall exclude records with `knowledge_ts` after `as_of`.

## Done when

- Startup automatically applies migrations and seeds a multi-year Yahoo Finance sample basket with zero paid API keys within `<= 5 min` (`OKR-1` Good).
- `adjustments.py` (`vwap` + geometric/proportional dividends), `universe.members()`, `features/retrieval.py`, and `factors.py` match analytical/PIT reference fixtures within `1e-6` (`OKR-5` Good, `INV-2`) and pass integration tests in CI (`OKR-4` Good).
- Data Health UI renders gap detection and lineage status without runtime errors.

## Boundaries

- Non-goal: Building `cvxpy` portfolio optimization routes (`E03`) or strategy backtest engines (`E04`).
- Touch point: Yahoo Finance (`yfinance`) — unauthenticated historical OHLCV and split/dividend actions.
- Touch point: Polygon / Alpaca / FRED — optional user-keyed historical bars and macro series.

## References

- parent — `_bmad-output/initiative-astraeus-v1/initiative-astraeus-v1.md`, section Capabilities
- prd — `_bmad-output/initiative-astraeus-v1/prd-astraeus-v1/prd-astraeus-v1.md`, section Epic map (`E02`)
- baseline — `docs/strategic-evolution-baseline.md`, sections 3–5

## Notes

- Saved from PRD (`E02`): Fix `adjustments.py` geometric/proportional dividend adjustment and `vwap` scaling, fix `features/retrieval.py` table naming and `factors.py` SQL/adjusted-bar reads, and fix `universe.members()` revision leakage.
