# Security Architecture

Status tags are defined in [architecture-overview.md](architecture-overview.md). Binding rules: `INV-1`, `INV-3`, `INV-4`, `INV-7`, `INV-8`, `AD-3`, `AD-4`, `AD-5`.

## Threat Model

Astraeus is a **single-operator analysis-only showcase** with a public `READ_ONLY_DEMO`. Main attack surfaces:
1. Unauthenticated API access or credential leaks on a public VPS.
2. Public demo mutation or unauthorized LLM/GPU spend.
3. **Indirect prompt injection** via untrusted SEC EDGAR filings, news text, or RSS/altdata ingested by the RAG pipeline (`M3`–`M4`).
4. Arbitrary tool invocation or fabricated numeric advice inside multi-agent workflows (`INV-8`).

There is no payment processing, no brokerage credentials, and no multi-tenant customer data.

## Controls

| Control | Rule | Status |
|---|---|---|
| Analysis-only (`INV-1`) | Zero order submission, broker credentials, OMS, or recommender buy/sell routes. Enforced by `scripts/import_audit.py`. | Policy `[Current / Live]`; widen audit in M0 |
| Fail-closed auth (`INV-3`) | Outside `local`, startup refuses `ASTRAEUS_AUTH_ENABLED=false`; non-health routes return `401`. | `[Current / Live]` |
| JWT & BFF proxy (`AD-4`) | HS256 (`iss=astraeus`, `aud=astraeus-api`), BFF tokens `<= 300 s`; browsers never see the signing secret. | `[Current / Live]` |
| RBAC | `VIEWER`, `ANALYST`, `OPERATOR`, `SERVICE` via `require_role(...)`. | `[Current / Live]` |
| Public path matching | Slash-boundary match prevents `/docs` exposing `/docs-secret`. | `[Current / Live]` |
| Zero dynamic SQL (`INV-4`) | Dynamic DDL/DML feature routes removed; add route-audit test in M0. | Removal `[Current / Live]`; test `(M0)` |
| `READ_ONLY_DEMO` (`INV-7`, `AD-5`) | `ReadOnlyDemoMiddleware` returns `403` (`astraeus.api.read_only_demo`) on mutations; anonymous `GET`/`HEAD` → `Role.VIEWER`. | FastAPI `[Current / Live]`; verify BFF `(M0)` |
| Middleware order (`AD-3`) | `ProxyHeadersMiddleware` registered last (outermost) so `RateLimitMiddleware` sees real client IP. | `[Current / Live]` |
| Rate limiting | `InMemoryRateLimiter` per client IP (process-local). Remove dead Redis limiter code in M0. | `[Current / Live]` |
| Error envelope | RFC 7807 `application/problem+json` with `trace_id` (no stack traces). | `[Current / Live]` |
| Secrets | `SecretStr`, `env-lint.py`, `gitleaks`. **Gap:** add `.env.prod` to `.gitignore` in M0! | Partly live; fix `(M0)` |
| Backups | Encrypt `pg_dump` (`age` / `rclone crypt`) + restore drill. Current dumps are **unencrypted**. | `(Planned — M5)` |
| Prompt-injection sandboxing | Wrap all retrieved filing/news text in `<untrusted_data>` XML tags; strict tool-arg schemas; never execute instructions from corpus text. | Helper exists in `libs/nlp/guardrails.py`; end-to-end LangGraph enforcement + tests `(M4)` |
| Agent budget & loop caps | Hard step limit + USD/token cap persisted per `AgentRun` in Postgres; exits to `budget_exceeded`. | `(Planned — M4)` |
| Citation & math verifier (`INV-8`) | Verifier node rejects uncited text claims or numeric figures lacking a persisted tool-call ID. | `(Planned — M4)` |
| Single-operator credential bootstrap | Document & implement env-hashed operator password / login bootstrap (currently undocumented in NextAuth credentials flow). | `(Planned — M0)` |

## Authentication Flow `[Current / Live]`

```mermaid
sequenceDiagram
    participant B as Browser
    participant W as Next.js (NextAuth 4)
    participant P as BFF Proxy (/api/proxy/*)
    participant A as FastAPI
    B->>W: "Sign in (credentials)"
    W-->>B: "Session cookie"
    B->>P: "Request /api/proxy/..."
    P->>P: "Mint HS256 JWT <= 300 s (iss astraeus, aud astraeus-api)"
    P->>A: "Forward with Bearer token"
    A->>A: "Verify sig, exp, iss, aud -> Principal + Role"
    A-->>P: "Response or application/problem+json"
```

## Public Deployment Checklist

1. `.env.prod` is git-ignored (`git check-ignore -v .env.prod`).
2. `ASTRAEUS_ENV=prod`, `ASTRAEUS_AUTH_ENABLED=true`, strong `ASTRAEUS_AUTH_JWT_SECRET`, `NEXTAUTH_SECRET`, and `DB_PASSWORD`.
3. `ASTRAEUS_API_FORWARDED_ALLOW_IPS` set to Caddy's address (never `*` if API port is exposed).
4. Only Caddy publishes ports `80`/`443`.
5. For public showcase: `ASTRAEUS_READ_ONLY_DEMO=true` and `ASTRAEUS_LLM_PROVIDER=replay`, loaded with a sanitized pre-seeded snapshot only.
