# Security Policy

See [docs/security-architecture.md](docs/security-architecture.md) for the full threat model and control matrix.

## Supported Versions

| Version | Supported |
|---------|-----------|
| `main`  | ✅        |

## Reporting a Vulnerability

1. **Do not** open a public GitHub issue.
2. Email `sahilsatyam@proton.me` (or open a private GitHub Security Advisory).
3. Include description, reproduction steps, and impact assessment.
4. Expected response time: 72 hours.

## Core Security Practices

- **Analysis-only boundary (`INV-1`):** Zero order submission, broker credentials, OMS, or recommender buy/sell routes; enforced by `scripts/import_audit.py`.
- **Secrets management:** No secrets in source control (`gitleaks` + `scripts/env-lint.py`). Production secrets belong in `.env.prod` (never committed — **note:** adding `.env.prod` to `.gitignore` is tracked in `M0`). Secrets use `SecretStr` and are redacted from structured logs.
- **Auth & RBAC (`INV-3`, `AD-3`, `AD-4`):** Fail-closed HS256 JWT auth outside `local`, `VIEWER`/`ANALYST`/`OPERATOR`/`SERVICE` RBAC, slash-boundary public path matching, and short-lived (`<= 300 s`) BFF proxy JWTs.
- **No dynamic SQL (`INV-4`):** Dynamic DDL/DML HTTP routes are removed.
- **Public demo isolation (`INV-7`):** `ASTRAEUS_READ_ONLY_DEMO=true` blocks non-health mutations (`403`, `astraeus.api.read_only_demo`) and serves pre-seeded snapshots anonymously via `GET` with `ASTRAEUS_LLM_PROVIDER=replay`.
- **LLM & RAG defenses (`INV-8`):** Retrieved filing/news chunks are wrapped in `<untrusted_data>` XML tags; strict tool-arg validation prevents indirect prompt injection; LangGraph step/cost caps terminate runaway loops; verifier enforces tool/chunk citations (end-to-end enforcement planned in `M4`).
- **Network & TLS:** Caddy terminates HTTPS (Let's Encrypt) and forwards only `/` and `/api/*`. PostgreSQL (`timescale/timescaledb-ha:pg16`) remains isolated on the internal Docker bridge network. (No Redis or MinIO in target topology, `AD-2`.)
- **Backups:** Current `scripts/backup-db.sh` dumps are **unencrypted**; encryption (`age` / `rclone crypt`) and a restore drill are planned in `M5`.
- **Supply chain:** Trivy config scanning (`infra-lint.yml`), SHA-pinned GitHub Actions, `uv.lock`, `package-lock.json`, and Dependabot.
