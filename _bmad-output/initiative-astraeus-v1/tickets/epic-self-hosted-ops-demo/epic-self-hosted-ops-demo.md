---
type: epic
title: "Single-Command Self-Hosted Ops & Read-Only Demo"
parent: initiative-astraeus-v1
covers:
  - CAP-5
okrs:
  - OKR-1
  - OKR-6
invariants:
  - INV-1
  - INV-3
  - INV-7
sources:
  - _bmad-output/initiative-astraeus-v1/initiative-astraeus-v1.md
  - _bmad-output/initiative-astraeus-v1/prd-astraeus-v1/prd-astraeus-v1.md
  - docs/strategic-evolution-baseline.md
companions: []
after:
  - epic-stage0-security-pruning-ci
  - epic-pit-marketdata-universe
  - epic-portfolio-cvxpy-risk-studio
refined: false
risk: medium
---

# Single-Command Self-Hosted Ops & Read-Only Demo

## Description

Packaging `E01` slim image/prod auth, `E02` seeded Yahoo basket, and `E03` Portfolio Studio, fix production Compose, Caddy reverse-proxy routing, automatic Alembic migrations, and encrypted `pg_restore` backups, and add `READ_ONLY_DEMO` mode so Astraeus deploys cleanly on a single VPS or laptop with one command.

## Outcome

An operator or evaluator deploys Astraeus via `docker compose up` in `<= 5 min` (`OKR-1`), with slim images (`OKR-6`), verified encrypted backup restore, and enforced `403 Forbidden` on mutations when `READ_ONLY_DEMO` is active (`INV-7`).

## OKRs

| ID | Measure | Baseline | Passable | Good | Excellent | How Measured | Owning Stories |
| --- | --- | --- | --- | --- | --- | --- | --- |
| OKR-1 | Cold-clone to seeded Data Health & Portfolio Tearsheet time (zero paid keys) | Fails (`404` routes, broken seed) | `<= 10 min` on clean laptop | `<= 5 min` (`make dev` / `compose up`) | `<= 2 min` prebuilt images | Timed CI/fresh-VM smoke script per release | Unrefined |
| OKR-6 | Core API Docker image footprint (without optional AI extras) | Multi-GB CUDA `torch` bloat | `<= 1.5 GB` compressed image | `<= 800 MB` compressed image | `<= 450 MB` multi-stage slim image | CI Docker build size check per release | Unrefined |

## Invariants

- **INV-1 — Strict Analysis-Only Boundary:** FastAPI and Next.js shall reject order submission, broker credential storage, and live or paper trade routing across all routes.
- **INV-3 — Fail-Closed API Security:** IF a request hits a non-health `prod` route without credentials outside `READ_ONLY_DEMO` GET routes, THEN FastAPI shall return `401`.
- **INV-7 — Read-Only Demo Guard:** WHILE `READ_ONLY_DEMO` is active, FastAPI shall reject non-health mutation requests with `403 Forbidden`.

## Done when

- Fresh VPS/VM `docker compose up` runs migrations, passes Caddy HTTPS + `/api/auth/*` routing, and boots Data Health + Portfolio Studio in `<= 5 min` (`OKR-1` Good) with core API image `<= 800 MB` (`OKR-6` Good).
- Encrypted `backup-db.sh` and `pg_restore` drill pass end-to-end.
- `READ_ONLY_DEMO` serves public read-only analytics while returning `403 Forbidden` on all non-health mutations (`INV-7`).

## Boundaries

- Non-goal: Kubernetes, Kafka, multi-tenancy, or automated cloud SaaS billing.
- Touch point: Caddy Reverse Proxy — TLS termination, `X-Forwarded-For` forwarding, and `/api/*` routing.

## References

- parent — `_bmad-output/initiative-astraeus-v1/initiative-astraeus-v1.md`, section Capabilities
- prd — `_bmad-output/initiative-astraeus-v1/prd-astraeus-v1/prd-astraeus-v1.md`, section Epic map (`E05`)
- baseline — `docs/strategic-evolution-baseline.md`, sections 3.B.5, 4

## Notes

- Saved from PRD (`E05`): Fix `compose.prod.yml` `ASTRAEUS_ENV` enum mismatch, add `--env-file`, `alembic upgrade head`, `Caddyfile` `handle_path` stripping, and encrypted `backup-db.sh` + `pg_restore` runbook; drop unused `Redis`/`pgvector` services from core Compose unless `arch-spine` retains `Redis` for rate-limiting.
- Open question: `OQ-4` — Should `READ_ONLY_DEMO` run against a pre-seeded `PostgreSQL + TimescaleDB` snapshot on a single VPS or a static export? Owner: Founder + Winston (`bmad-agent-architect`), needed before `E05` inception.
