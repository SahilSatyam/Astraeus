# Security Architecture

Status tags are defined in [architecture-overview.md](architecture-overview.md). Binding rules: `INV-1`, `INV-3`, `INV-4`, `INV-7`, `AD-3`, `AD-4`, `AD-5`.

## Threat Model

Astraeus is a single-operator, analysis-only tool. The assets are private portfolio holdings and the operator's data-provider keys. The main exposures are an unauthenticated API on a public VPS, a public read-only demo that must never accept writes, and secrets in configuration. There is no payment flow, no brokerage credential, and no multi-tenant data.

## Controls

| Control | Rule | Status |
|---------|------|--------|
| Analysis-only (`INV-1`) | No order submission, broker credentials, or trade routing anywhere. `scripts/import_audit.py` checks imports. | `[Current / Live]` as policy; audit scope widened in E01 Story 3 |
| Fail-closed auth (`INV-3`) | In any env other than `local`, `create_app` raises at startup if `ASTRAEUS_AUTH_ENABLED=false`. Non-health routes return `401` without credentials. | `[Current / Live]` |
| JWT | HS256, `iss=astraeus`, `aud=astraeus-api`. Secret from `ASTRAEUS_AUTH_JWT_SECRET`. Non-local envs refuse default dev secrets. | `[Current / Live]` |
| BFF token minting | `apps/web/src/app/api/proxy/[...path]/route.ts` signs HS256 JWTs with `jose` valid for 300 seconds or less. Browsers never hold the API secret. | `[Current / Live]` (Story 2 merged); lifetime cap per `AD-4` |
| RBAC | `Role` is `VIEWER`, `ANALYST`, `OPERATOR`, or `SERVICE`. `require_role(...)` guards mutations, for example `POST /md/backfill` and `POST /md/replay` need `OPERATOR` or `SERVICE`. | `[Current / Live]` |
| Public path matching | `public_paths` match on a slash boundary, so `/docs` does not also expose `/docs-secret`. | `[Current / Live]` |
| No dynamic SQL routes (`INV-4`) | The two former dynamic-SQL feature routes (registration and backfill) were deleted. A route-audit test should keep the count at zero. | `[Current / Live]` removal; audit test `(Planned — E01 Story 3)` |
| Read-only demo (`INV-7`, `AD-5`) | `ReadOnlyDemoMiddleware` returns RFC 7807 `403` for `POST`, `PUT`, `PATCH`, `DELETE` on non-health paths. Anonymous `GET`/`HEAD` map to `Role.VIEWER`. | `[Current / Live]` in FastAPI; BFF behavior to be verified |
| Middleware order (`AD-3`) | `ProxyHeadersMiddleware` is registered last so it runs outermost and `RateLimitMiddleware` sees the real client IP. `ASTRAEUS_API_FORWARDED_ALLOW_IPS` lists trusted proxy addresses (default `127.0.0.1`). In prod, set it to the Caddy address, not `*` unless the API port is unreachable except through Caddy. | `[Current / Live]` |
| Rate limiting | `InMemoryRateLimiter`, keyed by client IP, per-prefix limits from `ASTRAEUS_RATE_LIMIT_*`. State is per process and resets on restart. | `[Current / Live]` |
| Error envelope | RFC 7807 `application/problem+json`. Error bodies carry `trace_id`, not stack traces. | `[Current / Live]` |
| Secrets | `SecretStr` for passwords and keys. Never committed. `.env`, `.env.prod` are untracked. `scripts/env-lint.py` and `gitleaks` check `.env.example`. | `[Current / Live]` |
| TLS | Caddy provides automatic HTTPS. Traffic between containers on the Compose network is plain HTTP. | `[Current / Live]` in `compose.prod.yml` |
| Backups | Encrypted `pg_dump` and a tested `pg_restore` drill. Current `scripts/backup-db.sh` dumps are **not encrypted**. | `(Planned — E05)` |
| Supply chain | Trivy config scan (`infra-lint.yml`), `gitleaks`, ADR required for top-level dependency changes (`adr-check.yml`). | `[Current / Live]` |

## Authentication Flow

```mermaid
sequenceDiagram
    participant B as Browser
    participant W as Next.js with NextAuth 4
    participant P as BFF proxy route
    participant A as FastAPI
    B->>W: "sign in with credentials"
    W-->>B: "session cookie"
    B->>P: "request to /api/proxy/..."
    P->>P: "mint HS256 JWT, 300 s or less, iss astraeus, aud astraeus-api"
    P->>A: "forward to /path with Bearer token"
    A->>A: "verify signature, exp, iss, aud, then resolve Principal and Role"
    A-->>P: "response or problem+json"
    P-->>B: "response"
```

## Demo-Mode Guard

```mermaid
flowchart TD
    R["Request"] --> D{"ASTRAEUS_READ_ONLY_DEMO is true?"}
    D -->|"no"| N["Normal auth path"]
    D -->|"yes"| M{"Mutating method on a non-health path?"}
    M -->|"yes"| F["403 problem+json: astraeus.api.read_only_demo"]
    M -->|"no"| V["Serve as Role.VIEWER"]
```

## Operator Checklist for a Public Deployment

1. `ASTRAEUS_ENV=prod` (the enum is `local`, `ci`, `staging`, `prod`; never `production`).
2. Strong `ASTRAEUS_AUTH_JWT_SECRET` and `ASTRAEUS_DB_PASSWORD`. Startup rejects defaults.
3. `ASTRAEUS_AUTH_ENABLED=true`.
4. `ASTRAEUS_API_FORWARDED_ALLOW_IPS` set to the proxy address.
5. Only Caddy publishes ports 80 and 443. Do not publish `api:8000` or Postgres.
6. For a public showcase, set `ASTRAEUS_READ_ONLY_DEMO=true` and load a pre-seeded dataset only.

## Pruned / Non-Goals

| Item | Status | Note |
|------|--------|------|
| Prompt-injection isolation, output validation, LLM budget caps | `[Pruned / Removed]` | Applied to the removed agent and RAG scope. An optional `ai` profile is `[Deferred]` (`OQ-1`) and would need its own review. |
| Shared-store distributed rate limiting | `[Pruned / Removed]` | `apps/api/astraeus_api/rate_limit.py` still contains a Redis-backed limiter selected by `ASTRAEUS_RATE_LIMIT_REDIS_URL`. Delete it in E01 Story 3 (`AD-2`). |
| Object-store secrets and Redis passwords | `[Pruned / Removed]` | `libs/config` still defines these settings. Remove in E01 Story 3. |
| OIDC and multi-user identity | `[Pruned / Removed]` | Single-operator model |
| Broker credential storage | `[Pruned / Removed]` | `INV-1` |
