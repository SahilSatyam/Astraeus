# Astraeus

## Venture

- **What it is:** A local-first, strictly analysis-only **Interactive `cvxpy` Constraint & Portfolio Stress-Test Studio**. It lets an analyst import private CSV/JSON holdings, run convex portfolio optimization with interactive constraints, see explicit solver and infeasibility diagnostics, apply historical crisis stress overlays, and export reproducible risk tearsheets. It does not submit orders or perform live or paper trading.
- **Who it serves:** A solo quant analyst or developer running the studio locally or on a personal VPS, and technical reviewers or hiring evaluators who try the optional public `READ_ONLY_DEMO`. It is not a multi-tenant hosted SaaS.
- **v1 product wedge:** Private portfolio import and diagnostics built on `libs/portfolio`, with zero-key point-in-time market data, single-command self-hosting, and a read-only demo. The detailed scope is in `docs/adr/0002-cvxpy-constraint-stress-studio-pivot.md`.

## Stage

- **Product / repo state (updated 2026-12-29):** Pre-user codebase in transition from a broad quant/AI platform to the focused studio. The v1 build order is `E01` (security, pruning, truthful CI) → `E02` (zero-key PIT market data) → `E03` (portfolio and `cvxpy` risk studio) → `E05` (self-hosted ops and `READ_ONLY_DEMO`). `E04` (backtest and HMM regime lab) is deferred post-v1.
- **What is merged:** E01 Stories 1 and 2 (API auth/contracts/demo guard and the Next.js shell with signed BFF proxy). E01 Story 3 (dead-module pruning, image diet, and full CI gating) remains open.
- **What is not built:** `/portfolio/*` API routes, the portfolio studio UI, zero-key auto-seeding, and the production Compose/Caddy fixes. The existing `libs/portfolio` optimizers, constraints, stress scenarios, risk, and attribution code is the core asset; it is not yet exposed through the API or web UI.
- **Deployment model:** Laptop or single VPS with Docker Compose. The optional public `READ_ONLY_DEMO` is planned for `E05` and is not live.

## Metrics

- **External users:** 0 (last recorded 2026-12-05; no public deployment yet).
- **Paying customers:** 0 (last recorded 2026-12-05). Billing and multi-tenancy are non-goals.
- **Live deployment:** Not yet deployed to production (last recorded 2026-12-05).

## Runway

- **Infra budget:** Target single-VPS footprint of 2–4 vCPU and 4–8 GB RAM, estimated at about $30–$50/month. These are planning targets from `docs/infrastructure-evaluation.md`, not measured production costs. Exact current monthly spend is an open question. No paid market-data or LLM key is required for the zero-key first run.
- **Funding / revenue:** Bootstrapped, self-funded personal project. No fundraising ask and no revenue plan currently active.
- **Time:** Solo engineer; a two-year project horizon was noted at inception.

## The ask

- None. No fundraising, customer, or hiring ask is active.

## Documents

- `decisions/2026-12-06-cvxpy-stress-studio-pivot.md` — Product and scope pivot decision (`Review: 2027-03-05 · open`).

## History

- **2026-12-05:** Founder dropped live and paper trading, broker integrations, OMS, and execution infrastructure; Astraeus became strictly an analysis project.
- **2026-12-06:** Founder accepted the pivot to a local-first interactive `cvxpy` constraint and portfolio stress-test studio. v1 narrowed to `E01` → `E02` → `E03` → `E05`; `E05` `READ_ONLY_DEMO` moved ahead of `E04`, which was deferred post-v1. Multi-agent AI, NLP/RAG in core, Redis, MinIO, and vector search were placed out of scope. See `docs/adr/0002-cvxpy-constraint-stress-studio-pivot.md`.

## Open business questions

- Does the narrow studio produce enough solo-analyst utility to justify the local Docker stack, or should `libs/portfolio` also ship as a standalone Python/`uv` or `marimo` tool?
- Which success outcome matters most: regular personal use, adoption by other solo analysts, or engineering-showcase value?
- Should the optional public demo run against a pre-seeded Postgres snapshot or a lighter static export (`OQ-4`)?
