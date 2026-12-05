---
title: 'Repair Next.js navigation, charts, and signed BFF proxy'
type: feature
ticket: '2'
created: '2026-12-06'
status: built
baseline_revision: 'c9ef547b69603df48e2c2d5216b580848d282abe'
route: full
route_source: auto
risk: medium
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context:
  - _bmad-output/initiative-astraeus-v1/arch-spine-astraeus-v1/arch-spine-astraeus-v1.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** E01-REQ-09, E01-REQ-10, E01-REQ-11, E01-REQ-12, E01-REQ-13, E01-REQ-14, E01-REQ-15, INV-1, INV-7, OKR-1, OKR-4

**Problem:** `/api/proxy/[...path]` sends invalid/unsigned tokens lacking `iss`/`aud`/`exp <= 300s`, lacks `READ_ONLY_DEMO` handling, and crashes on non-JSON/problem responses; browser `api-client.ts` bypasses `/api/proxy` to `localhost:8000`; `Sidebar`, `CommandPalette`, and `HomePage` link to 404/deleted shells and `(recommendations)/approve` UI; `PriceChart` calls removed v4 APIs under `as any`; `StatusBar` never queries backend readiness; and `vitest`/`eslint` fail due to missing `vite` and `typescript@^7`.

**Approach:** Mint signed HS256 JWTs (`iss`, `aud`, `exp <= 300s`) with `jose` and enforce `READ_ONLY_DEMO` (`403` mutations / anon `GET` passthrough) in `/api/proxy/[...path]` and `middleware.ts`, route `api-client.ts` through `/api/proxy`, delete the 10 dead shells and approval UI while repairing surviving navigation (`/`, `/login`, `/data-health`), upgrade `PriceChart` to `lightweight-charts` v5 and `StatusBar` to poll `/api/proxy/readyz`, and repair `package.json`/`package-lock.json` so `vitest`, `eslint`, `tsc`, and `next build` pass.

## Boundaries & Constraints

**Always:** INV-1 (zero order submission, broker credentials, approval, or trade-routing UI), INV-7 (`403 Forbidden` on non-health mutations while `ASTRAEUS_READ_ONLY_DEMO=true`). All browser API fetches must go through `/api/proxy/*` (never `localhost:8000` or `/api/auth/*`), preserving NextAuth `/api/auth/*` ownership (`AD-4`) and forwarding RFC 7807 `application/problem+json` errors.

**Never:** Do not modify Python backend code (`apps/api`, `libs/*`), `infra/docker/` (`E05`), CI workflows or Python pruning (`1.3`), or build new `/portfolio` or `/backtests` screens (`E03`–`E04`).

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|---|---|---|---|---|
| E01-REQ-09 / INV-7 | Demo BFF `GET` vs `POST` | `ASTRAEUS_READ_ONLY_DEMO=true`, anon `GET` vs `POST /api/proxy/md/bars` | `GET` forwards without bad `Authorization` header; `POST` blocked before FastAPI | `403` `application/problem+json` |
| E01-REQ-10 | Signed BFF proxy JWT | Valid NextAuth session calling `/api/proxy/md/bars` | `Authorization: Bearer <HS256>` with `iss=astraeus`, `aud=astraeus-api`, `exp - iat <= 300` | `500` if signing secret missing |
| E01-REQ-11 | Unauthenticated proxy call | No session token, `ASTRAEUS_READ_ONLY_DEMO=false` | Rejected directly by BFF (not redirected to `/login`) | `401 Unauthorized` JSON |
| E01-REQ-12 | Navigation & Data Health | Open `/`, `/login`, `/data-health`, `Sidebar`, `CommandPalette` | All links resolve to surviving routes (`0` `404`s); `/data-health` fetches `/api/proxy/md/*` | Problem payload propagated |
| E01-REQ-13 | `PriceChart` v5 & `StatusBar` | Mount `PriceChart` with candles; mount `StatusBar` vs `/api/proxy/readyz` | `chart.addSeries(CandlestickSeries/HistogramSeries, ...)` called; `StatusBar` shows `Connected` on `ok` | `Disconnected` on 503/error |
| E01-REQ-14 / INV-1 | Dead shells & approval UI deleted | Inspect routes/requests for `/approve`, `/holdings`, `/backtests`, `/copilot`, etc. | 10 dead pages + approval/trade UI removed; `0` approval forms | `404` on deleted routes |
| E01-REQ-15 | Web tooling suite | Run `npm test`, `npm run lint`, `tsc --noEmit`, `npm run build` | All 4 commands exit `0` | Any non-zero exit blocks |

</frozen-after-approval>

## Code Map

- `apps/web/package.json` & `package-lock.json` -- Downgrade `typescript` (`^5.9.3` for `@typescript-eslint/typescript-estree` `<6.1.0`), add `vite` (`^7` or `^8`) for `vitest@5.1.2`, declare `jose` (`^4.15.9`).
- `apps/web/src/app/api/proxy/[...path]/route.ts` (L1–117) -- Sign HS256 JWTs (`jose.SignJWT`, `exp <= 300s`, `iss`, `aud`), enforce `ASTRAEUS_READ_ONLY_DEMO` (`403` mutations / anon `GET`/`HEAD` passthrough), export `HEAD`/`PATCH`, preserve `application/problem+json` and non-JSON upstream bodies.
- `apps/web/src/middleware.ts` (L12–52) -- Exempt `/api/proxy` with slash-boundary matching; allow page reads when `ASTRAEUS_READ_ONLY_DEMO=true`.
- `apps/web/src/lib/api-client.ts` (L8–190) & `apps/web/src/app/(research)/data-health/page.tsx` -- Route `API_BASE` to `/api/proxy`, remove `reco`/`hitl`/`agents` clients, align `DataHealthRun`/`DataGap` with `/md/runs` (`BackfillResponse`) and `/md/gaps` (`GapEntry`).
- `apps/web/src/components/{sidebar,command-palette}.tsx`, `apps/web/src/app/page.tsx`, `apps/web/src/hooks/use-rbac.ts` -- Keep links strictly to `/` and `/data-health`; remove dead route links and `canApproveRecommendations`.
- `apps/web/src/app/{(recommendations),(portfolio),(quant),(research)/{features,news,copilot}}` -- Delete all 10 dead/approval pages.
- `apps/web/src/components/charts/price-chart.tsx` (L35–105) & `apps/web/src/components/status-bar.tsx` (L1–37) -- Upgrade `PriceChart` to `lightweight-charts` v5 `addSeries(CandlestickSeries/HistogramSeries, ...)` without `as any`; wire `StatusBar` to poll `/api/proxy/readyz` via TanStack Query.
- `apps/web/e2e/navigation.spec.ts` -- Update smoke assertions for surviving `/`, `/data-health`, `/login` routes and `StatusBar`.

## Tasks & Acceptance

**Execution:**
- [x] `apps/web/package.json` & `apps/web/package-lock.json` -- Pin `typescript@^5.9.3`, add `vite` (`^7`/`^8`) and `jose@^4.15.9`, reinstall with `npm install --legacy-peer-deps` -- Repairs `eslint`, `vitest`, and explicit `jose` dep (`E01-REQ-15`, `E01-REQ-10`).
- [x] `apps/web/src/app/api/proxy/[...path]/route.ts` & `apps/web/src/middleware.ts` -- Implement `jose` HS256 JWT signing (`iss`, `aud`, `exp <= 300s`), `ASTRAEUS_READ_ONLY_DEMO` (`403` `problem+json` mutations / anon `GET`/`HEAD`), `401` unauth rejection, `HEAD`/`PATCH` handlers, upstream content-type passthrough, and middleware slash-boundary exemption -- Secures BFF proxy (`E01-REQ-09`, `E01-REQ-10`, `E01-REQ-11`).
- [x] `apps/web/src/app/` (delete 10 dead/approval pages), `apps/web/src/components/{sidebar,command-palette}.tsx`, `apps/web/src/app/page.tsx`, `apps/web/src/hooks/use-rbac.ts`, `apps/web/src/lib/api-client.ts`, `apps/web/src/app/(research)/data-health/page.tsx` -- Remove 8 placeholder shells + `/approve` + `/copilot` + `reco`/`hitl`/`agents` clients, repair nav links to `/` and `/data-health`, route `api-client.ts` via `/api/proxy`, align `/data-health` with `/md/runs` and `/md/gaps` -- Eliminates 404s, direct backend URLs, and approval UI (`E01-REQ-12`, `E01-REQ-14`).
- [x] `apps/web/src/components/charts/price-chart.tsx` & `apps/web/src/components/status-bar.tsx` -- Replace removed v4 methods with typed `addSeries(CandlestickSeries/HistogramSeries, ...)`; poll `/api/proxy/readyz` in `StatusBar` -- Restores charts and live backend status (`E01-REQ-13`).
- [x] `apps/web/src/app/api/proxy/[...path]/route.test.ts`, `apps/web/src/components/charts/price-chart.test.tsx`, `apps/web/src/components/status-bar.test.tsx`, `apps/web/src/components/navigation.test.tsx`, `apps/web/e2e/navigation.spec.ts` -- Unit-test BFF demo/JWT/401/error forwarding, `PriceChart` v5, `StatusBar`, and surviving nav links; update Playwright route smoke -- Proves all matrix scenarios (`E01-REQ-09`–`E01-REQ-15`).

**Acceptance Criteria:**
- E01-REQ-09: WHILE `ASTRAEUS_READ_ONLY_DEMO=true`, `/api/proxy/*` shall forward anonymous `GET`/`HEAD` requests and reject mutations with `403` `application/problem+json` before reaching FastAPI.
- E01-REQ-10: WHEN an authenticated user calls `/api/proxy/*`, the BFF shall attach an HS256 JWT with `iss`, `aud`, and `exp - iat <= 300` verifiable by `astraeus_auth.decode_token`.
- E01-REQ-11: IF an unauthenticated caller hits `/api/proxy/*` outside `READ_ONLY_DEMO`, THEN the BFF shall return `401` JSON without redirecting to `/login`.
- E01-REQ-12: WHEN an operator uses `Sidebar`, `CommandPalette`, or `HomePage`, every link shall resolve to `/`, `/data-health`, or `/login` (`0` `404`s) and `/data-health` shall fetch via `/api/proxy/md/*`.
- E01-REQ-13: WHEN `PriceChart` and `StatusBar` mount, `PriceChart` shall use `lightweight-charts` v5 `addSeries` APIs without `as any` and `StatusBar` shall reflect `/api/proxy/readyz`.
- E01-REQ-14: WHEN checking `apps/web/src/app/`, the 8 placeholder shells, `/approve`, and `/copilot` plus all approval/trade-routing forms shall be absent.
- E01-REQ-15: WHEN running `npm test`, `npm run lint`, `./node_modules/.bin/tsc --noEmit --incremental false`, and `npm run build` in `apps/web`, all 4 shall exit `0`.

## Implementation Notes

## Plan Change Log

## Review Triage Log

- **Pass 1 (`quick`)** — Verdicts: `high: 0, medium: 3, low: 0, false: 0, maybe-false: 0`
  - `apps/web/e2e/navigation.spec.ts:1-36` — **Verdict:** `medium` | **Route:** `patch` | **Evidence:** Verified `apps/web/playwright.config.ts:20-24` starts `npm run dev` without `ASTRAEUS_READ_ONLY_DEMO=true` and `apps/web/src/middleware.ts:51-63` redirects unauthenticated `/` to `/login`, so all 4 tests hit `/login` instead of `/` and never verify `/login`. Patched `navigation.spec.ts` to verify `/login`, sign in with default operator credentials, and smoke-test `/`, `/data-health`, `Ctrl+K`, `StatusBar`, and `/approve` `404`.
  - `apps/web/src/app/(research)/data-health/page.tsx:105-108` — **Verdict:** `medium` | **Route:** `patch` | **Evidence:** Verified `formatDate` (`formatters.ts:62-64`) slices UTC `.toISOString()` while `formatTime` (`formatters.ts:52-59`) uses local `toLocaleTimeString` without `timeZone: 'UTC'`, producing off-by-one-day timestamps in non-UTC timezones. Patched `formatTime` to use `timeZone: 'UTC'` consistently (and added unit coverage).
  - `apps/web/package.json:26,56-57` — **Verdict:** `medium` | **Route:** `patch` | **Evidence:** Verified `AGENTS.md` and `CONTRIBUTING.md` require `docs/adr/NNNN-*.md` with `**Status**: ...` before changing dependencies, and `docs/adr/` did not exist. Added `docs/adr/0001-web-tooling-and-jose-jwt.md` (`**Status**: accepted`) covering `typescript@^5.9.3`, `vite@^7`, and `jose@^4.15.9`.

## Design Notes

- **BFF HS256 JWT signing (`route.ts`):** Use `new SignJWT({ sub, role, name, type: 'access' }).setProtectedHeader({ alg: 'HS256' }).setIssuer(issuer).setAudience(audience).setIssuedAt(now).setExpirationTime(now + 300).sign(secretBytes)` where `secretBytes = new TextEncoder().encode(process.env.ASTRAEUS_AUTH_JWT_SECRET || process.env.NEXTAUTH_SECRET)`.
- **`StatusBar` auth edge case (`status-bar.tsx`):** On `/login` (or when unauthenticated outside `READ_ONLY_DEMO`), `/api/proxy/readyz` returns `401`. Treat `200` + `status === 'ok'` as `Connected`, `503`/network failure as `Disconnected`, and `401` on `/login` quietly as `Disconnected` without throwing console/unhandled errors.
- **`DataHealthPage` schema mapping (`api-client.ts`, `data-health/page.tsx`):** Map FastAPI `BackfillResponse` (`run_id`, `source`, `status`, `rows_written`, `started_at`) and `GapEntry` (`symbol`, `resolution`, `expected_ts`, `detected_at`, `resolved_at`) directly so `/data-health` works against live `/md/runs` and `/md/gaps`.

## Verification

**Commands:**
- `cd apps/web && npm test` -- expected: all Vitest unit suites pass (`0` failures, `0` skipped)
- `cd apps/web && npm run lint` -- expected: `eslint` exits `0`
- `cd apps/web && ./node_modules/.bin/tsc --noEmit --incremental false` -- expected: exits `0`
- `cd apps/web && npm run build` -- expected: `next build` exits `0`
- `python3` / `node` JWT parity check against `astraeus_auth.tokens.decode_token` (or `uv run --offline pytest apps/api/tests/unit/test_security_and_routes.py`) -- expected: BFF-minted HS256 JWT passes FastAPI `decode_token`
