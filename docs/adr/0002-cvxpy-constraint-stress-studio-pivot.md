# 0002 — Pivot to a Local-First Interactive `cvxpy` Constraint & Portfolio Stress-Test Studio

**Status**: superseded by 0003
**Date**: 2026-12-06

> **Superseded (2026-12-29).** Read [ADR-0003](0003-full-suite-quant-rag-langgraph-gpu.md) for the active architecture. This file is preserved for history. Note: `company/decisions/2026-12-05-analysis-only-scope.md` referenced below was removed in PR #148; the analysis-only policy it established is carried forward in `company/decisions/2026-12-29-resume-flagship-architecture.md`.

## Context

Astraeus began as an "AI-powered quantitative research, multi-agent copilot, and trading platform". Three inputs changed that:

1. **Scope decision.** On 2026-12-05 the founder made the project strictly analysis-only (`company/decisions/2026-12-05-analysis-only-scope.md`). Order execution, brokers, OMS, and reconciliation loops are out.
2. **Competitive research.** `research-solo-quant-workbench-niche.md` (removed historical planning doc) falsified the general self-hosted FastAPI + Next.js workbench thesis. Notebooks, marimo, and DuckDB/Parquet serve code-first quants. Free browser tools serve click-first allocators. OpenBB's commercial arm wound down in August 2026. The only surviving wedge is private, local-first portfolio risk with interactive `cvxpy` constraint diagnostics, plus its value as an engineering showcase.
3. **Code audit.** `docs/strategic-evolution-baseline.md` recorded that most multi-agent, RAG, NLP, streaming, and recommender modules had zero production call sites, and that CI ran 238 of 940 tests.

The PRD (`prd-astraeus-v1.md`) and architecture spine (`arch-spine-astraeus-v1.md`) already encode this direction. This ADR records it as a repository decision so that documentation, dependencies, and infrastructure can be aligned to it.

## Decision

1. **Product identity.** Astraeus is a **Local-First Interactive `cvxpy` Constraint & Portfolio Stress-Test Studio**: strictly analysis-only, deterministic-first, single-operator self-hosted, with an optional public `READ_ONLY_DEMO`.
2. **v1 wedge and build order: E01 → E02 → E03 → E05.**
   - E01: security, contracts, pruning, truthful CI.
   - E02: zero-key point-in-time market data and universe.
   - E03: portfolio and `cvxpy` risk studio (`libs/portfolio`).
   - E05: single-command self-hosted ops and `READ_ONLY_DEMO`.
3. **E05 moves ahead of E04.** A hosted read-only demo is the cheapest way to test whether anyone wants the studio (research open question 3). The Backtest and HMM Regime Lab (E04, `libs/strategy`, `libs/regime`) stays in the repository as deterministic libraries and is **deferred post-v1**. It re-enters only after E01–E03 and E05 are live and validated.
4. **Binding architecture.** Architecture decisions `AD-1`..`AD-7` and invariants `INV-1`..`INV-7` in `arch-spine-astraeus-v1.md` govern all work.
5. **Pruned and removed from core.** See the Pruned / Non-Goals table below. These items leave the core runtime and default images.
6. **Deferred post-v1.** Optional single-call research briefs behind an `ai` profile (`OQ-1`), real-time streaming (`OQ-2`), and the backtest and regime lab (E04).
7. **Package names are frozen (`AD-1`).** Surviving `astraeus_*` packages keep their names. There is no 19-to-7 rename.

## Pruned / Non-Goals

| Cut | Why |
|-----|-----|
| Order execution, brokers, OMS, kill-switches, 5-second reconciliation | `INV-1`; analysis-only decision |
| Multi-agent orchestration, recommender, human-in-the-loop approval routes, prompt registry | No production call sites; opaque recommendations are a non-goal (`AD-1`) |
| FinBERT, topic modeling, spaCy, cross-encoder reranking, CUDA `torch`, vector search, time-series foundation-model sidecar | Multi-GB images breach `OKR-6` (core API image of 800 MB or less); not needed for the wedge (`AD-1`) |
| Redis, MinIO, Celery, Kubernetes, Kafka/Redpanda | Single-VPS solo operation needs none of them (`AD-2`); rate limiting is in process |
| Multi-tenancy, self-serve OAuth signup, billing | Not a hosted SaaS |
| Dynamic SQL DDL/DML routes (`INV-4`) | Unauthenticated schema mutation is a security defect |

## Consequences

- **Documentation.** Every document in `docs/` is labelled by status: `[Current / Live]` (verified against `main`), `[Target v1]` (planned epic), `[Deferred]`, or `[Pruned / Removed]`. Planned features are never described as live. TimesFM assessment moved to `docs/archive/`.
- **Code drift is expected and tracked.** At the time of this ADR, `main` still mounts the legacy agent, altdata, RAG, HITL, and recommender routers. It still ships the legacy cache and object-store services in compose files, still sets an invalid environment value in `compose.prod.yml`, and still depends on the RAG and agent-runtime packages from `apps/api`. Each item is scheduled for removal in E01 Story 3 or E05. Documents describe the target and flag the drift explicitly.
- **Success measure.** The `OKR-1`..`OKR-6` bands in `initiative-astraeus-v1.md` remain proposed targets pending founder confirmation.
- **Review.** Revisit after E03 and the `READ_ONLY_DEMO` launch, and no later than the review date of the analysis-only scope decision (2027-03-05).

## References

- `company/decisions/2026-12-05-analysis-only-scope.md`
- `prd-astraeus-v1.md` (removed; summarized in `docs/architecture-overview.md`)
- `arch-spine-astraeus-v1.md` (removed; summarized in `docs/architecture-overview.md`)
- `research-solo-quant-workbench-niche.md` (removed)
- `docs/adr/0001-web-tooling-and-jose-jwt.md`
