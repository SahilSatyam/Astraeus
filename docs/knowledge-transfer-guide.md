# Knowledge Transfer Guide

Status tags are defined in [architecture-overview.md](architecture-overview.md). This is the handover summary for someone taking over Astraeus. It reflects `main` and the v1 plan as of this revision.

## What the System Does

Astraeus is a local-first, strictly analysis-only workbench. Its purpose (decision: [ADR-0002](adr/0002-cvxpy-constraint-stress-studio-pivot.md)) is to let one analyst import private holdings, run convex portfolio optimizations with interactive constraints, see infeasibility and solver diagnostics explicitly, apply historical crisis stress overlays, and export reproducible risk tearsheets. Market data is seeded for free from Yahoo Finance.

### Why this scope

Competitive research (`research-solo-quant-workbench-niche.md`) found that a general self-hosted quant workbench has no defensible niche. The surviving niche is private, local-first portfolio risk with interactive `cvxpy` diagnostics, which browser tools cannot express and notebook libraries do not wrap in a UI. A hosted `READ_ONLY_DEMO` doubles as an engineering showcase.

### Success measures (proposed, not confirmed)

`OKR-1`..`OKR-6` in `_bmad-output/initiative-astraeus-v1/initiative-astraeus-v1.md`: cold start in 5 minutes or less, solve plus render in 5 seconds or less, zero unauthenticated non-health routes, full CI, 1e-6 math parity, core image of 800 MB or less. The founder has not confirmed these bands.

## Where Things Stand

| Epic | State |
|------|-------|
| E01 Stage 0 | Stories 1 and 2 merged (PRs #123, #124). Story 3 open: prune dead modules and CUDA dependency, fix Dockerfiles, make CI run everything and gate deploy. |
| E02 PIT data | Not started |
| E03 Portfolio studio | Not started. This is the highest-uncertainty epic and the product wedge. |
| E05 Ops and demo | Not started apart from the demo-guard middleware |
| E04 Backtest and regime lab | Deferred post-v1 |

Order: E01 → E02 → E03 → E05.

## Architecture in One Page

- **Modular monolith.** `apps/api` (FastAPI) calls pure Python libraries in process. `apps/web` (Next.js 16) is the UI and a BFF proxy. `apps/workers` becomes a one-shot seed job. `postgres` (TimescaleDB 2.15) is the only data store. `caddy` fronts production.
- **Request path:** browser → `/api/proxy/*` → BFF mints HS256 JWT (300 seconds or less) → FastAPI. Middleware order, outermost first: `ProxyHeadersMiddleware`, `ReadOnlyDemoMiddleware`, `RateLimitMiddleware`, `RequestContextMiddleware`.
- **Core engine:** `libs/portfolio`. Optimizers (`mvo`, `black_litterman`, `cvar`, `risk_parity`), 8 constraint modules, 4 stress scenarios, VaR/CVaR, Brinson and factor attribution, report builders. Pure math with no web dependencies.
- **Data model:** bitemporal `event_ts` and `knowledge_ts` for market and feature data (`INV-2`). Details in [domain-model.md](domain-model.md) and [database-guide.md](database-guide.md).
- **Security:** fail-closed JWT auth, role-based access, no dynamic SQL routes, demo-mode `403` on mutations. Details in [security-architecture.md](security-architecture.md).

## Request Journey (target, `(Planned — E03)` for the portfolio steps)

```mermaid
flowchart LR
    B["Browser"] --> P["BFF proxy: sign HS256 JWT"]
    P --> A["FastAPI: auth, demo guard, rate limit"]
    A --> S["libs/portfolio solve in asyncio.to_thread"]
    S --> D[("TimescaleDB: AdjustedBar reads, OptimizationRun write")]
    S --> A
    A --> P
    P --> B
```

## Key Decisions and Where They Live

| Topic | Location |
|-------|----------|
| Analysis-only scope | `company/decisions/2026-12-05-analysis-only-scope.md` |
| Pivot and epic order | [ADR-0002](adr/0002-cvxpy-constraint-stress-studio-pivot.md) |
| Web tooling pins and direct `jose` dependency | [ADR-0001](adr/0001-web-tooling-and-jose-jwt.md) |
| Architecture decisions and invariants | `_bmad-output/initiative-astraeus-v1/arch-spine-astraeus-v1/arch-spine-astraeus-v1.md` |
| Requirements and open questions | `_bmad-output/initiative-astraeus-v1/prd-astraeus-v1/prd-astraeus-v1.md` |
| Original defect audit (historical) | [strategic-evolution-baseline.md](strategic-evolution-baseline.md) |

## Open Questions

| ID | Question | Needed by |
|----|----------|-----------|
| `OQ-1` | Build or drop optional single-call research briefs | After E05 |
| `OQ-2` | Bring back streaming as an optional daemon | After E05 |
| `OQ-3` | Also ship `libs/portfolio` as a standalone `uv` or `marimo` tool | After E03 feedback |
| `OQ-4` | Demo hosting: live snapshot on a VPS or static export | Before E05 |
| `OQ-5` | Default open-source `cvxpy` solver (`CLARABEL`, `HIGHS`, `SCS`) | E03 start |

## Known Risks

1. **Wedge validation.** No evidence yet that solo quants will run a Docker stack for this. The `READ_ONLY_DEMO` and E03 feedback are the test.
2. **Scope for one engineer.** Four epics remain. E01 to E03 is the minimum viable release.
3. **Data source fragility.** Yahoo Finance is unofficial. Lineage, the DLQ, and CSV import contain the blast radius.
4. **Math correctness.** Known defects in the baseline (zeroed factor betas, VaR unit scale, dividend adjustment) must be fixed with reference fixtures before any number is shown to a user.
5. **Fallback behavior in `libs/portfolio`.** A constraint-relaxation fallback executor exists; the studio must not use it (`INV-5`).

## Gotchas

- `make test` runs only unit-marked tests. Use `uv run pytest` for the full suite.
- Run Alembic from `libs/db/`.
- The web test and lint tooling was repaired in E01 Story 2; CI does not run it yet.
- `compose.prod.yml` is not production-ready until E05.
- `.env.prod` is not git-ignored today. Do not create it until that is fixed.

## Pruned / Non-Goals

The AI copilot, multi-agent workflows, NLP pipelines, recommender, streaming, and the 12-route web terminal described in older documents are `[Pruned / Removed]` or `[Deferred]`. Treat any remaining code for them as scheduled for deletion. See [system-components.md](system-components.md).
