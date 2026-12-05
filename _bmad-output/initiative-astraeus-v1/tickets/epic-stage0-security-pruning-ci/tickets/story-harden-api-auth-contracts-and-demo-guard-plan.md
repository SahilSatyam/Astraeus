---
title: 'Harden API auth, contracts, SQL routes, and demo guard'
type: feature
ticket: '1'
created: '2026-12-05'
status: built
baseline_revision: 'e2f33f5ba35a34d5bc64c6ad8b6e4f4bc382e3f6'
route: full
route_source: auto
risk: high
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context:
  - _bmad-output/initiative-astraeus-v1/arch-spine-astraeus-v1/arch-spine-astraeus-v1.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** E01-REQ-01, E01-REQ-02, E01-REQ-03, E01-REQ-04, E01-REQ-05, E01-REQ-06, E01-REQ-07, E01-REQ-08, INV-1, INV-3, INV-4, INV-7, OKR-3

**Problem:** 26 of 31 non-health FastAPI routes lack auth, `features.py` exposes dynamic SQL DDL/DML endpoints, `libs/auth` skips `iss`/`aud` JWT checks, uses prefix-unsafe `startswith`, and permits `enabled=False` outside `local`, `ProxyHeadersMiddleware` sits inside `RateLimitMiddleware`, `READ_ONLY_DEMO` is missing, and 7 `astraeus_contracts` models fail runtime validation due to `TYPE_CHECKING` imports.

**Approach:** Enforce `get_current_user` / `require_role` across all non-health routes, delete `features` register/backfill routes, harden `libs/auth` JWT/slash-boundary/env validation, wire `ASTRAEUS_READ_ONLY_DEMO` (`403` mutations / `Role.VIEWER` GETs), register `ProxyHeadersMiddleware` outermost, and move `datetime`/`date`/`Decimal` imports to module top level in `astraeus_contracts`.

## Boundaries & Constraints

**Always:** INV-1 (zero order/broker/trade-routing routes), INV-3 (fail-closed `401` on `prod` non-health routes outside `READ_ONLY_DEMO` GETs), INV-4 (zero dynamic SQL DDL/DML routes), INV-7 (`403 Forbidden` on non-health mutations during `READ_ONLY_DEMO`). Preserve unauthenticated `/healthz`, `/readyz`, `/version`, `/metrics` and RFC 7807 `AstraeusError` responses.

**Never:** Do not touch Next.js BFF/UI (`1.2`), delete dead routers/libs (`recommender`, `agent_runtime`, `ensemble`, `hitl`, `agents`, `rag`, `altdata`, `graphify-out/`), modify Dockerfiles/`MinIOSettings`/`RedisSettings` guards/`mypy`/CI (`1.3`), or alter `marketdata`/`portfolio`/`strategy` math (`E02`–`E04`).

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|---|---|---|---|---|
| E01-REQ-01 / INV-3 | Unauthenticated `prod` route | Non-health route, no token, `READ_ONLY_DEMO=false` | Handler blocked | `401 Unauthorized` |
| E01-REQ-02 | Invalid bearer JWT | Expired, forged, wrong `iss`, or wrong `aud` | `decode_token` rejects | `401 Unauthorized` |
| E01-REQ-03 | Proxied rate-limit key | `POST` from trusted CIDR + `X-Forwarded-For` | Keyed on client IP, not proxy IP | `429` per client IP |
| E01-REQ-04 | Prefix-collision path | `GET /docs_evil` or `/health_bypass`, no token | Not treated as public | `401 Unauthorized` |
| E01-REQ-05 | Disabled auth outside `local` | `AuthSettings(enabled=False)` in `ci`/`staging`/`prod` | Startup fails fast | `ValueError` |
| E01-REQ-06 / INV-4 | Dynamic SQL feature routes | `POST /features/register` or `/features/x/backfill` | Routes absent from OpenAPI | `404` / `405` |
| E01-REQ-07 / INV-7 | Demo mode read vs mutation | `ASTRAEUS_READ_ONLY_DEMO=true`, anon `GET` vs `POST` | `GET` gets `Role.VIEWER`; mutation blocked | `403` `problem+json` |
| E01-REQ-08 | Contract runtime validation | Import & `model_validate` all `astraeus_contracts` models | `__pydantic_complete__` is `True` | Zero `PydanticUserError` |
| INV-1 | Analysis-only OpenAPI audit | Inspect all FastAPI routes | `0` order/broker routes; `0` unguarded non-health routes | Audit fails on match |

</frozen-after-approval>

## Code Map

- `libs/contracts/astraeus_contracts/{marketdata,signals}.py` -- Move `datetime`, `Decimal`, `date` from `if TYPE_CHECKING:` to top level.
- `libs/config/astraeus_config/base.py` (L130–147) & `.env.example` -- Add `read_only_demo: bool = False` (`ASTRAEUS_READ_ONLY_DEMO`).
- `libs/auth/astraeus_auth/config.py` (L13–90) -- Reject `enabled=False` when `ASTRAEUS_ENV != "local"`; add `read_only_demo: bool` and `/version` in `public_paths`.
- `libs/auth/astraeus_auth/tokens.py` (L27–97) -- Enable `verify_iss`/`verify_aud` in `decode_token`; add `"aud": settings.jwt_audience` in `create_service_token`.
- `libs/auth/astraeus_auth/dependencies.py` (L35–95) -- Slash-boundary `public_paths` check; `Role.VIEWER` on anonymous `GET`/`HEAD` in `read_only_demo`.
- `apps/api/astraeus_api/{middleware,app}.py` -- Add `ReadOnlyDemoMiddleware`, sync `settings.read_only_demo`/`env`, register `ProxyHeadersMiddleware` last (outermost). Reuse `errors.py`; keep `routes/health.py` unchanged.
- `apps/api/astraeus_api/routes/features.py` (L126–324) -- Delete `register_feature_route` and `trigger_backfill_route`; guard `GET`s.
- `apps/api/astraeus_api/routes/{marketdata,altdata,rag,agents,recommender}.py` -- Guard `GET`s with `get_current_user` and `POST`s with `require_role(Role.OPERATOR, Role.SERVICE)`.

## Tasks & Acceptance

**Execution:**
- [x] `libs/contracts/astraeus_contracts/{marketdata,signals}.py` -- Move `datetime`, `Decimal`, `date` imports to module top level -- Fixes 7 incomplete Pydantic models (`E01-REQ-08`).
- [x] `libs/config/astraeus_config/base.py` & `.env.example` -- Add `Settings.read_only_demo` and `ASTRAEUS_READ_ONLY_DEMO=false` -- Satisfies config and `env-lint.py` (`E01-REQ-07`).
- [x] `libs/auth/astraeus_auth/{config,tokens,dependencies}.py` -- Reject `enabled=False` outside `local`, verify `iss`/`aud` (plus `aud` in service tokens), enforce slash-boundary `public_paths`, issue `Role.VIEWER` on anon demo `GET`/`HEAD` -- Fixes auth gaps (`E01-REQ-02`, `E01-REQ-04`, `E01-REQ-05`, `E01-REQ-07`).
- [x] `apps/api/astraeus_api/{middleware,app}.py` -- Add `ReadOnlyDemoMiddleware`, sync `settings` to `auth_settings`, register `ProxyHeadersMiddleware` last -- Enforces demo `403` and client IP rate limiting (`E01-REQ-03`, `E01-REQ-07`).
- [x] `apps/api/astraeus_api/routes/{features,marketdata,altdata,rag,agents,recommender}.py` -- Remove `POST /features/register` and `POST /features/{name}/backfill`; guard all `GET`s (`get_current_user`) and `POST`s (`require_role(Role.OPERATOR, Role.SERVICE)`) -- Eliminates SQL DDL/DML and unguarded routes (`E01-REQ-01`, `E01-REQ-06`).
- [x] `libs/contracts/tests/unit/test_contracts_runtime.py`, `libs/auth/tests/test_auth.py`, `libs/config/tests/unit/test_settings.py`, `apps/api/tests/unit/test_security_and_routes.py` -- Test every matrix scenario plus OpenAPI route/INV-1 introspection -- Verifies all E01-S1 invariants.

**Acceptance Criteria:**
- E01-REQ-01: WHEN any non-health route is called in `prod` without credentials outside `READ_ONLY_DEMO` GETs, FastAPI shall return `401` and OpenAPI shall show `0` unguarded non-health routes.
- E01-REQ-02: WHEN a JWT fails signature, `exp`, `iss`, or `aud` checks, `decode_token` shall raise `TokenError` and routes shall return `401`.
- E01-REQ-03: WHEN a trusted-proxy request sends `X-Forwarded-For`, `RateLimitMiddleware` shall rate-limit by the forwarded client IP.
- E01-REQ-04: WHEN a path shares a `public_paths` prefix without a `/` boundary, `get_current_user` shall reject unauthenticated callers with `401`.
- E01-REQ-05: WHEN `AuthSettings(enabled=False)` boots with `ASTRAEUS_ENV` outside `local`, `AuthSettings` shall raise `ValueError`.
- E01-REQ-06: WHEN OpenAPI or `/features/*` is inspected, `POST /features/register` and `POST /features/{name}/backfill` shall be absent.
- E01-REQ-07: WHILE `ASTRAEUS_READ_ONLY_DEMO` is true, FastAPI shall reject non-health mutations with `403` (`application/problem+json`) and resolve anon `GET`/`HEAD` as `Role.VIEWER`.
- E01-REQ-08: WHEN all `astraeus_contracts` models are validated with payloads, all schemas shall build cleanly with zero `PydanticUserError`s.

## Implementation Notes

## Plan Change Log

## Review Triage Log

- **Pass 1 (`quick`)** — Verdicts: `high: 1, medium: 0, low: 0, false: 0, maybe-false: 0`
  - `libs/auth/astraeus_auth/tokens.py:40-50` & `libs/auth/tests/test_auth.py:118-131` — **Verdict:** `high` | **Route:** `patch` | **Evidence:** Verified in `.venv/lib/python3.14/site-packages/jose/jwt.py:142-146,320-321,354-357,480-485` that `require_aud` and `require_exp` default to `False` and `_validate_aud`/`_validate_exp` return early when absent; `test_missing_iss_or_aud_raises` omitted both `iss` and `aud`, masking missing-`aud` and missing-`exp` bypasses. Patched by requiring `aud`, `exp`, and `iss` in `decode_token` and testing each missing claim separately.

## Design Notes

- **Slash-boundary matching (`dependencies.py`):** Compare `path == "/"` for root, else `path == p.rstrip("/") or path.startswith(f"{p.rstrip('/')}/")`.
- **Middleware LIFO & demo guard (`app.py`, `middleware.py`):** Register `RequestContextMiddleware` -> `RateLimitMiddleware` -> `ReadOnlyDemoMiddleware` -> `ProxyHeadersMiddleware` (last = outermost), so `ProxyHeadersMiddleware` resolves `request.client.host` before `RateLimitMiddleware`, and `ReadOnlyDemoMiddleware` returns RFC 7807 `ProblemDetails(status=403)` on non-health `POST|PUT|PATCH|DELETE` when `read_only_demo` is true.
- **Demo `GET` vs bad tokens (`dependencies.py`):** In `get_current_user`, validate any supplied `Bearer` token first (still returning `401` on invalid tokens); only return `Principal.from_role("demo", Role.VIEWER)` when `credentials is None`, `request.method in {"GET", "HEAD"}`, and `read_only_demo` is true.
- **Programmatic `Settings` sync (`app.py`):** Sync `auth_settings.read_only_demo = settings.read_only_demo` and reject `settings.env != Environment.LOCAL and not auth_settings.enabled` in `create_app`.

## Verification

**Commands:**
- `uv run --offline pytest libs/contracts libs/auth libs/config apps/api` -- expected: all tests pass (`0` failures, `0` skipped)
- `uv run --offline ruff check apps/api libs/auth libs/contracts libs/config` -- expected: `All checks passed!`
- `uv run --offline ruff format --check apps/api libs/auth libs/contracts libs/config` -- expected: exit `0`
- `uv run --offline mypy apps/api libs/auth libs/contracts libs/config` -- expected: `Success: no issues found`
- `uv run --offline python scripts/import_audit.py && uv run --offline python scripts/env-lint.py` -- expected: exit `0`
