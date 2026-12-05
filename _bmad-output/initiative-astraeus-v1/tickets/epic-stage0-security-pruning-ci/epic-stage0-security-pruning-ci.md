---
type: epic
title: "Stage 0 — Security, Contracts, Pruning & Truthful CI"
parent: initiative-astraeus-v1
covers:
  - CAP-1
okrs:
  - OKR-1
  - OKR-3
  - OKR-4
  - OKR-6
invariants:
  - INV-1
  - INV-3
  - INV-4
  - INV-6
  - INV-7
sources:
  - _bmad-output/initiative-astraeus-v1/initiative-astraeus-v1.md
  - _bmad-output/initiative-astraeus-v1/prd-astraeus-v1/prd-astraeus-v1.md
  - _bmad-output/initiative-astraeus-v1/arch-spine-astraeus-v1/arch-spine-astraeus-v1.md
  - docs/strategic-evolution-baseline.md
companions:
  - _bmad-output/initiative-astraeus-v1/arch-spine-astraeus-v1/arch-spine-astraeus-v1.md
after: []
refined: true
risk: high
---

# Stage 0 — Security, Contracts, Pruning & Truthful CI

## Description

Lock down unauthenticated API routes and dynamic SQL execution, fix `libs/contracts` runtime `TYPE_CHECKING` imports, prune ~60% of dead execution/multi-agent/CUDA bloat, repair broken Next.js navigation and tooling, and turn on full Python + Web CI gating deployment.

## Outcome

A developer or CI runner builds a slim CUDA-free API image, passes retained Python and Next.js checks (`OKR-4`, `OKR-6`), exposes zero unauthenticated or dynamic SQL DDL/DML routes (`OKR-3`), and clears the Next.js shell and startup path for `E02`–`E03` (`OKR-1`).

## OKRs

| ID | Measure | Baseline | Passable | Good | Excellent | How Measured | Owning Stories |
| --- | --- | --- | --- | --- | --- | --- | --- |
| OKR-1 | Cold-clone to seeded Data Health & Portfolio Tearsheet time (zero paid keys) | Fails (`404` routes, broken seed) | `<= 10 min` on clean laptop | `<= 5 min` (`make dev` / `compose up`) | `<= 2 min` prebuilt images | Timed CI/fresh-VM smoke script per release | S2 |
| OKR-3 | Unauthenticated non-health endpoints & arbitrary SQL DDL/DML routes | `27/32` unauthenticated; `2` SQL DDL routes | `0` SQL DDL/DML routes; auth enforced in `prod` | `100%` protected routes covered by auth/RBAC tests | Automated security scan + penetration checklist pass | FastAPI route audit test on every CI push | S1, S3 |
| OKR-4 | Automated CI execution across retained Python suite and Next.js web app | `238/940` Python tests; `0%` Web checks | `100%` retained unit tests + `tsc` + `next build` pass | Full retained Python unit+integration + `vitest` + Playwright smoke pass | Coverage `>= 80%` on `quant`/`portfolio` + property checks | GitHub Actions workflow gate before deploy | S2, S3 |
| OKR-6 | Core API Docker image footprint (without optional AI extras) | Multi-GB CUDA `torch` bloat | `<= 1.5 GB` compressed image | `<= 800 MB` compressed image | `<= 450 MB` multi-stage slim image | CI Docker build size check per release | S3 |

## Invariants

- **INV-1 — Strict Analysis-Only Boundary:** FastAPI and Next.js shall reject order submission, broker credential storage, and live or paper trade routing across all routes.
- **INV-3 — Fail-Closed API Security:** IF a request hits a non-health `prod` route without credentials outside `READ_ONLY_DEMO` GET routes, THEN FastAPI shall return `401`.
- **INV-4 — No Dynamic SQL DDL/DML Routes:** FastAPI shall expose zero routes that construct or execute dynamic SQL DDL or table-altering DML from user input.
- **INV-6 — Verification Gate Floor:** IF `OKR-3` Passable or `OKR-4` Passable fails, THEN GitHub Actions CI shall block deployment.
- **INV-7 — Read-Only Demo Guard:** WHILE `READ_ONLY_DEMO` is active, FastAPI shall reject non-health mutation requests with `403 Forbidden`.

## Requirements

- **E01-REQ-01 (OKR-3) — Fail-Closed Route Authentication:** IF a request hits a non-health `prod` route without credentials outside `READ_ONLY_DEMO` GETs, THEN FastAPI shall return `401`.
- **E01-REQ-02 — Invalid JWT Rejection:** IF a bearer token fails signature, expiry, issuer, or audience checks, THEN `libs/auth` shall return `401`.
- **E01-REQ-03 — Proxy Header Precedence:** FastAPI shall register `ProxyHeadersMiddleware` outermost in LIFO order using trusted proxy CIDRs.
- **E01-REQ-04 — Slash-Boundary Public Paths:** `libs/auth` shall match `public_paths` only on exact path equality or slash boundaries.
- **E01-REQ-05 — Fail Startup on Disabled Prod Auth:** IF `ASTRAEUS_AUTH_ENABLED` is false outside `local`, THEN `AuthSettings` shall raise `ValueError` at startup.
- **E01-REQ-06 (OKR-3) — Remove Dynamic SQL Feature Routes:** FastAPI shall remove `POST /features/register` and `POST /features/{name}/backfill` routes across all routers.
- **E01-REQ-07 — Demo Read-Only API Guard:** WHILE `ASTRAEUS_READ_ONLY_DEMO` is true, FastAPI shall reject non-health mutations with `403` while issuing `Role.VIEWER` on GETs.
- **E01-REQ-08 — Unconditional Runtime Contract Imports:** `astraeus_contracts` shall import `datetime`, `date`, and `Decimal` at module top level so Pydantic schemas validate at runtime.
- **E01-REQ-09 — Demo BFF Proxy Guard:** WHILE `ASTRAEUS_READ_ONLY_DEMO` is true, `Next.js BFF` shall pass unauthenticated `GET` reads while rejecting mutations with `403`.
- **E01-REQ-10 — Signed BFF Proxy JWT:** WHEN an authenticated operator calls `/api/proxy/*`, `Next.js BFF` shall attach an HS256 JWT expiring within `300 s`.
- **E01-REQ-11 — Reject Unauthenticated Proxy Calls:** IF an unauthenticated caller hits `/api/proxy/*` outside `READ_ONLY_DEMO`, THEN `Next.js BFF` shall return `401`.
- **E01-REQ-12 (OKR-1) — Next.js Navigation Recovery:** WHEN an operator opens sidebar or palette links, `Next.js` shall resolve surviving routes without `404` responses.
- **E01-REQ-13 — PriceChart v5 and StatusBar Recovery:** `apps/web` shall render `PriceChart` via `lightweight-charts` v5 while `StatusBar` displays live backend health.
- **E01-REQ-14 — Delete Dead Shells and Order UI:** `apps/web` shall remove the `8` placeholder shells plus any approval or trade-routing UI.
- **E01-REQ-15 (OKR-4) — Web Tooling Pass:** `apps/web` shall pass `vitest`, `eslint`, `tsc`, and `next build` with zero configuration failures.
- **E01-REQ-16 — Prune Dead Execution and Worker Modules:** `Repository Cleanup` shall delete `recommender`, `agent_runtime`, `ensemble`, `TopicModeler`, `StreamingWorker`, `OutboxRelay`, `graphify-out/`, and dead routers.
- **E01-REQ-17 — Decouple Core CUDA Dependencies:** `apps/api` and `libs/portfolio` shall remove `rag`, `nlp`, `altdata`, `entities`, and `celery` from core installs.
- **E01-REQ-18 (OKR-6) — Slim API Container Build:** `apps/api` Dockerfile shall build with `uv 0.12.17` and root `.dockerignore` at `800 MB` or less compressed.
- **E01-REQ-19 (OKR-4) — Full Retained CI and Deploy Gate:** WHEN a pull request runs, `GitHub Actions CI` shall pass `ruff`, retained `pytest`, and Web checks before `deploy.yml` executes.
- **E01-REQ-20 (OKR-3) — Config Cleanup and Truth Audits:** `libs/config` shall drop MinIO/Redis secret crashes while `import_audit.py`, `env-lint.py`, and `README.md` pass truth checks.

## Story Coverage Matrix

| Story | Chunky Vertical Slice | Requirements Covered | Binding Invariants | OKRs Moved |
| --- | --- | --- | --- | --- |
| **S1** | Harden API auth, contracts, SQL routes, and demo guard | E01-REQ-01, E01-REQ-02, E01-REQ-03, E01-REQ-04, E01-REQ-05, E01-REQ-06, E01-REQ-07, E01-REQ-08 | INV-1, INV-3, INV-4, INV-7 | OKR-3 |
| **S2** | Repair Next.js navigation, charts, and signed BFF proxy | E01-REQ-09, E01-REQ-10, E01-REQ-11, E01-REQ-12, E01-REQ-13, E01-REQ-14, E01-REQ-15 | INV-1, INV-7 | OKR-1, OKR-4 |
| **S3** | Prune dead execution/CUDA bloat and enforce truthful CI | E01-REQ-16, E01-REQ-17, E01-REQ-18, E01-REQ-19, E01-REQ-20 | INV-1, INV-6 | OKR-3, OKR-4, OKR-6 |

## Done when

- Zero dynamic SQL DDL/DML routes remain and `100%` of protected routes pass auth/RBAC tests (`OKR-3` Good, `INV-3`, `INV-4`).
- Retained Python unit tests (with `E02`–`E04` math/PIT regressions tracked until their epics close) and `apps/web` `vitest`/`eslint`/`tsc`/`next build` pass in CI (`OKR-4` Passable, `INV-6`).
- Dead modules (`libs/recommender`, `/hitl`, `/approve`, `WorkflowOrchestrator`, `TopicModeler`, `StreamingWorker`/`OutboxRelay`, 8 dead web routes, `celery`, `graphify-out/`, CUDA `torch` from core API) are removed and `apps/api` image sits `<= 800 MB` (`OKR-6` Good).
- Next.js navigation, HS256 BFF proxy auth, and local startup prerequisites boot cleanly without `404` route mismatches, unblocking `E02`–`E03` onboarding (`OKR-1` Passable prerequisite).

## Boundaries

- Non-goal: Fixing `libs/marketdata` adjustments, `libs/portfolio` math, or `libs/strategy` backtester logic (owned by `E02`–`E04`).
- Non-goal: Renaming surviving `astraeus_*` packages (`AD-1`).

## References

- parent — `_bmad-output/initiative-astraeus-v1/initiative-astraeus-v1.md`, section Capabilities
- prd — `_bmad-output/initiative-astraeus-v1/prd-astraeus-v1/prd-astraeus-v1.md`, section Epic map (`E01`)
- architecture — `_bmad-output/initiative-astraeus-v1/arch-spine-astraeus-v1/arch-spine-astraeus-v1.md`, sections Invariants and decisions (`AD-1`–`AD-6`), Structural seed and operations
- baseline — `docs/strategic-evolution-baseline.md`, sections 3–5

## Notes

- Decision (2026-12-05): Skipped separate `prd-epic`; `E01` brownfield stabilization scope is settled by `prd-astraeus-v1.md` and `arch-spine-astraeus-v1.md` (`AD-1`–`AD-6`).
- Decision (2026-12-05): Sequence `E01` stories as `S1` (API auth/contracts/SQL/demo) -> `S2` (Next.js shell/charts/signed BFF, waiting on `S1`) -> `S3` (dead/CUDA pruning & full Python+Web CI gate, waiting on `S1` & `S2` so CI runs and passes all Web checks cleanly).
- Decision (2026-12-05): Keep surviving `astraeus_*` package names per `arch-spine` `AD-1` rather than renaming 19 libraries to 7.
- Decision (2026-12-05): `E01` repairs existing broken Next.js navigation and charts; defer Sally (`bmad-agent-ux-designer`) UX System until net-new screens in `E03` (`Portfolio & cvxpy Risk Studio`).
- Assumption: Staged `mypy` strictness (`arch-spine` deferred item) enforces `strict=true` on `apps/api`, `libs/auth`, `libs/contracts`, and `libs/config` in `E01`, while leaving `astraeus_portfolio` and `astraeus_strategy` overrides for `E03`/`E04` hardening.
- Assumption: Surviving `apps/web` route tree (`arch-spine` deferred item) retains `/`, `/login`, and `/data-health` in `E01` (reserving `/portfolio` and `/backtests` for `E03`–`E04`), forwarding RFC 7807 `application/problem+json` error payloads from `/api/proxy/*`.
- Saved from PRD (`E01`): Remove `libs/recommender`, `/hitl`, `/approve`, `WorkflowOrchestrator`, `TopicModeler`, `StreamingWorker`/`OutboxRelay`, 8 dead web routes, `celery` dep, `graphify-out/`, and `TYPE_CHECKING` runtime bugs in `libs/contracts`; fix `ProxyHeadersMiddleware` order, `public_paths` slash boundaries, HS256 BFF proxy auth, `PriceChart` v4 APIs, and `README.md`.
