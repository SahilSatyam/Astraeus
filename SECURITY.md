# Security Policy

## Supported Versions

| Version | Supported |
|---------|-----------|
| main    | ✅        |

## Reporting a Vulnerability

If you discover a security vulnerability in Astraeus, please report it
responsibly:

1. **Do not** open a public GitHub issue.
2. Email: sahilsatyam@proton.me (or open a private security advisory on GitHub).
3. Include: description, reproduction steps, impact assessment.
4. Expected response time: 72 hours.

## Security Practices

### Secrets Management
- No secrets in source control — enforced by gitleaks in pre-commit and CI.
- Production secrets stored in `.env.prod` on the host (never committed) and validated at startup.
- Local development uses `.env` files (gitignored).

### Dependency Scanning
- Trivy scans configurations on push/PR.
- Dependabot monitors for known CVEs in dependencies.
- `uv.lock` and `package-lock.json` pin exact versions.

### Authentication & Authorization
- Backend: JWT tokens with role-based access control (RBAC).
- Frontend: NextAuth with JWT session strategy.
- Strategy and agent workflows require explicit `analyst` / `operator` permissions.

### Network Security
- Caddy reverse proxy terminates TLS (Let's Encrypt) and forwards only public traffic (`/` and `/api/*`, `/ws/*`).
- Database, Redis, and MinIO remain isolated on the internal Docker bridge network.

### Data Protection
- Passwords and API keys stored as `SecretStr` and scrubbed from structured logs via `Redactor`.
- Database backups encrypted/stored separately in object storage.

### CI/CD Security
- Import audit enforces the analysis-only boundary (no broker SDK imports in agent/recommender packages).
- Third-party GitHub Actions pinned by commit SHA.
