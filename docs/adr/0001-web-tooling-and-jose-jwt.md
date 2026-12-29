# 0001 — Pin Web Tooling (`typescript@^5.9.3`, `vite@^7`) and Explicit `jose@^4.15.9`

**Status**: accepted
**Date**: 2026-12-06

## Context

`apps/web/package.json` previously declared `"typescript": "^7"`, omitted `"vite"` (a required peer dependency of `vitest@5.1.2`), and relied on `"jose"` only transitively through `next-auth`. As a result:

1. `npm run lint` (`eslint` with `@typescript-eslint/typescript-estree@8.60.0`) crashed at runtime because `typescript-estree` requires `typescript >=4.8.4 <6.1.0`.
2. `npm test` (`vitest@5.1.2`) failed at startup with `ERR_MODULE_NOT_FOUND: Cannot find package 'vite'`.
3. `apps/web/src/app/api/proxy/[...path]/route.ts` imports `SignJWT` from `jose` directly to mint short-lived HS256 JWTs for FastAPI (`AD-4`), which requires `jose` as a direct dependency rather than an implicit transitive dependency.

## Decision

Update `apps/web/package.json` and `apps/web/package-lock.json` to:

- Pin `"typescript": "^5.9.3"` in `devDependencies`, matching `@typescript-eslint/typescript-estree`'s supported range (`<6.1.0`) and TypeScript 5.9 compatibility with Next.js 16 and React 19.
- Add `"vite": "^7"` in `devDependencies` to satisfy `vitest@5.1.2`'s non-optional `vite` peer dependency (`^6.4.0 || ^7.0.0 || ^8.0.0`).
- Declare `"jose": "^4.15.9"` in `dependencies`, matching the `jose@4.15.9` version already resolved by `next-auth@4.24.15` to avoid duplicate bundle/version skew.

## Consequences

- `vitest`, `eslint`, `tsc --noEmit`, and `next build` run cleanly in `apps/web`.
- The BFF proxy relies on an explicit, version-locked `jose` dependency aligned with `next-auth`.
- Upgrading to TypeScript 6+ or `jose` 5+ later remains straightforward once `@typescript-eslint/typescript-estree` and `next-auth` support them.

## Post-Decision Note (2026-12-29)

- Dependabot subsequently bumped `vite` from `^7` to `^8` (`9ce91e8`, still within `vitest@5.1.2`'s peer range `^6.4.0 || ^7.0.0 || ^8.0.0`) and `next` from `16.4.6` to `16.5.1` (`e57db65`). `typescript` remains pinned at `^5.9.3` and `jose` at `^4.15.9`. See [technology-stack.md](../technology-stack.md) for current manifest versions.
