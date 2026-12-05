---
id: 2
type: story
title: "Repair Next.js navigation, charts, and signed BFF proxy"
parent: epic-stage0-security-pruning-ci
covers:
  - E01-REQ-09
  - E01-REQ-10
  - E01-REQ-11
  - E01-REQ-12
  - E01-REQ-13
  - E01-REQ-14
  - E01-REQ-15
okrs:
  - OKR-1
  - OKR-4
invariants:
  - INV-1
  - INV-7
context:
  - _bmad-output/initiative-astraeus-v1/arch-spine-astraeus-v1/arch-spine-astraeus-v1.md
after:
  - 1
refined: true
hitl: false
risk: medium
---

# Repair Next.js navigation, charts, and signed BFF proxy

## Description

Consuming Story 1's FastAPI JWT verification and `READ_ONLY_DEMO` API support, fixes broken Next.js navigation, `PriceChart` v5 APIs, `StatusBar`, and `vitest`/`eslint` tooling, removes dead UI shells, and signs `<= 300 s` HS256 JWTs in `/api/proxy/[...path]`—unblocking Story 3's Web CI gate (`AD-4`, `AD-5`).

## Requirements

- **E01-REQ-09 — Demo BFF Proxy Guard:** WHILE `ASTRAEUS_READ_ONLY_DEMO` is true, `Next.js BFF` shall pass unauthenticated `GET` reads while rejecting mutations with `403`.
- **E01-REQ-10 — Signed BFF Proxy JWT:** WHEN an authenticated operator calls `/api/proxy/*`, `Next.js BFF` shall attach an HS256 JWT expiring within `300 s`.
- **E01-REQ-11 — Reject Unauthenticated Proxy Calls:** IF an unauthenticated caller hits `/api/proxy/*` outside `READ_ONLY_DEMO`, THEN `Next.js BFF` shall return `401`.
- **E01-REQ-12 (OKR-1) — Next.js Navigation Recovery:** WHEN an operator opens sidebar or palette links, `Next.js` shall resolve surviving routes without `404` responses.
- **E01-REQ-13 — PriceChart v5 and StatusBar Recovery:** `apps/web` shall render `PriceChart` via `lightweight-charts` v5 while `StatusBar` displays live backend health.
- **E01-REQ-14 — Delete Dead Shells and Order UI:** `apps/web` shall remove the `8` placeholder shells plus any approval or trade-routing UI.
- **E01-REQ-15 (OKR-4) — Web Tooling Pass:** `apps/web` shall pass `vitest`, `eslint`, `tsc`, and `next build` with zero configuration failures.

## Invariants & Boundaries

- Binding invariants: `INV-1` (Strict Analysis-Only Boundary), `INV-7` (Read-Only Demo Guard).
- Must not change: Browser code must not bypass `/api/proxy/*`; Caddy `/api/auth/*` NextAuth ownership remains intact (`AD-4`).

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E01-REQ-09 | `ASTRAEUS_READ_ONLY_DEMO=true` on `GET` vs `POST` to `/api/proxy/*` | `GET` forwards cleanly; `POST` returns `403` before backend | `vitest` BFF unit tests |
| E01-REQ-10 | Authenticated session calling `/api/proxy/md/bars` | Signed `HS256` JWT passes FastAPI `decode_token` with `exp - iat <= 300` | `vitest` + FastAPI test |
| E01-REQ-11 | Anonymous request to `/api/proxy/md/bars` with demo mode off | Returns `401 Unauthorized` | `vitest` negative test |
| E01-REQ-12 | Click all sidebar & command-palette links | Surviving routes (`/`, `/login`, `/data-health`) return `200`, `0` `404`s | Playwright route smoke |
| E01-REQ-13 | Mount `PriceChart` & `StatusBar` against `/readyz` | Chart renders v5 series; `StatusBar` shows connected status | `vitest` component tests |
| E01-REQ-14 | Request deleted `(recommendations)/approve` or placeholder routes | Routes deleted; `0` trade/approval UI forms present | Route grep + Playwright |
| E01-REQ-15 | Run `npm test`, `npm run lint`, `npx tsc --noEmit`, `npm run build` | All 4 commands exit `0` | CLI + Playwright build |

Verify: Running `npm test`, `npm run lint`, `npx tsc --noEmit`, `npm run build`, and Playwright route smoke checks passes with zero `404` links and signed HS256 BFF proxy requests.

## References

- parent — `_bmad-output/initiative-astraeus-v1/tickets/epic-stage0-security-pruning-ci/epic-stage0-security-pruning-ci.md`, section Requirements
- architecture — `_bmad-output/initiative-astraeus-v1/arch-spine-astraeus-v1/arch-spine-astraeus-v1.md`, decisions `AD-4`, `AD-5`

## Notes

- Assumption: Surviving `E01` web routes are `/`, `/login`, and `/data-health` (reserving `/portfolio` and `/backtests` for `E03`–`E04`), forwarding RFC 7807 `application/problem+json` errors through `/api/proxy/*`.
- Brownfield pointers for `story-plan`: inspect `apps/web/package.json`, `apps/web/src/app/api/proxy/[...path]/route.ts`, `apps/web/src/app/(recommendations)/`, and `PriceChart` / `StatusBar` components.
- Story 1.1 now enforces require_iss=True (astraeus), require_aud=True (astraeus-api), and require_exp=True in decode_token; Story 1.2 BFF HS256 JWT minting must include iss, aud, and exp claims.
