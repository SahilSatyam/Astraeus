---
id: 1
type: story
title: "Harden API auth, contracts, SQL routes, and demo guard"
parent: epic-stage0-security-pruning-ci
covers:
  - E01-REQ-01
  - E01-REQ-02
  - E01-REQ-03
  - E01-REQ-04
  - E01-REQ-05
  - E01-REQ-06
  - E01-REQ-07
  - E01-REQ-08
okrs:
  - OKR-3
invariants:
  - INV-1
  - INV-3
  - INV-4
  - INV-7
context:
  - _bmad-output/initiative-astraeus-v1/arch-spine-astraeus-v1/arch-spine-astraeus-v1.md
after: []
refined: true
hitl: false
risk: high
---

# Harden API auth, contracts, SQL routes, and demo guard

## Description

Secures all non-health FastAPI endpoints, removes arbitrary SQL DDL/DML routes, fixes runtime contract models, and enforces `READ_ONLY_DEMO` (`403` on mutations)—handing off verified HS256 JWT validation and API wiring to Stories 2 and 3 (`AD-3`, `AD-5`, `AD-6`).

## Requirements

- **E01-REQ-01 (OKR-3) — Fail-Closed Route Authentication:** IF a request hits a non-health `prod` route without credentials outside `READ_ONLY_DEMO` GETs, THEN FastAPI shall return `401`.
- **E01-REQ-02 — Invalid JWT Rejection:** IF a bearer token fails signature, expiry, issuer, or audience checks, THEN `libs/auth` shall return `401`.
- **E01-REQ-03 — Proxy Header Precedence:** FastAPI shall register `ProxyHeadersMiddleware` outermost in LIFO order using trusted proxy CIDRs.
- **E01-REQ-04 — Slash-Boundary Public Paths:** `libs/auth` shall match `public_paths` only on exact path equality or slash boundaries.
- **E01-REQ-05 — Fail Startup on Disabled Prod Auth:** IF `ASTRAEUS_AUTH_ENABLED` is false outside `local`, THEN `AuthSettings` shall raise `ValueError` at startup.
- **E01-REQ-06 (OKR-3) — Remove Dynamic SQL Feature Routes:** FastAPI shall remove `POST /features/register` and `POST /features/{name}/backfill` routes across all routers.
- **E01-REQ-07 — Demo Read-Only API Guard:** WHILE `ASTRAEUS_READ_ONLY_DEMO` is true, FastAPI shall reject non-health mutations with `403` while issuing `Role.VIEWER` on GETs.
- **E01-REQ-08 — Unconditional Runtime Contract Imports:** `astraeus_contracts` shall import `datetime`, `date`, and `Decimal` at module top level so Pydantic schemas validate at runtime.

## Invariants & Boundaries

- Binding invariants: `INV-1` (Strict Analysis-Only Boundary), `INV-3` (Fail-Closed API Security), `INV-4` (No Dynamic SQL DDL/DML Routes), `INV-7` (Read-Only Demo Guard).
- Must not change: `/healthz`, `/readyz`, and `/version` unauthenticated probe behavior or RFC 7807 `AstraeusError` envelope.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E01-REQ-01 | `GET` any non-health route in `prod` without token | Returns `401 Unauthorized`; `0` routes left unguarded | `pytest` route audit |
| E01-REQ-02 | Expired, forged, wrong-`iss`, or wrong-`aud` bearer JWT | `decode_token` rejects and endpoint returns `401` | `pytest` JWT negative suite |
| E01-REQ-03 | Proxied request with `X-Forwarded-For` from trusted CIDR | `RateLimitMiddleware` keys client IP, not proxy IP | `pytest` middleware test |
| E01-REQ-04 | Request to `/docs_evil` or `/health_bypass` | Prefix collision rejected with `401` | `pytest` auth boundary test |
| E01-REQ-05 | Boot `AuthSettings(enabled=False)` with `ASTRAEUS_ENV=prod` | Raises `ValueError` at startup | `pytest` config validation |
| E01-REQ-06 | `POST /features/register` or `/features/x/backfill` | Routes absent (`404`/`405`); `0` SQL DDL/DML endpoints | `pytest` OpenAPI audit |
| E01-REQ-07 | `ASTRAEUS_READ_ONLY_DEMO=true` on `GET` vs `POST` | `GET` succeeds as `Role.VIEWER`; `POST` returns `403` | `pytest` demo mode suite |
| E01-REQ-08 | Import all models in `astraeus_contracts` & construct payloads | All schemas validate cleanly with zero `PydanticUserError` | `pytest` contracts suite |

Verify: Running the FastAPI route-audit, auth negative, and contracts suites confirms zero unprotected non-health routes, zero dynamic SQL DDL/DML routes, valid runtime contract schemas, and `403` demo mutation blocking.

## References

- parent — `_bmad-output/initiative-astraeus-v1/tickets/epic-stage0-security-pruning-ci/epic-stage0-security-pruning-ci.md`, section Requirements
- architecture — `_bmad-output/initiative-astraeus-v1/arch-spine-astraeus-v1/arch-spine-astraeus-v1.md`, decisions `AD-3`, `AD-5`, `AD-6`

## Notes

- High-risk security check beyond criteria: Run automated OpenAPI introspection asserting every non-health route declares `get_current_user` or `require_role`, and verify `INV-1` zero order-execution routes exist.
- Brownfield pointers for `story-plan`: inspect `apps/api/astraeus_api/app.py`, `apps/api/astraeus_api/routes/features.py`, `libs/auth/astraeus_auth/{config,dependencies,tokens}.py`, and `libs/contracts/astraeus_contracts/`.
