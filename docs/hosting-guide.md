# Astraeus — Hosting & Deployment Guide

Status tags are defined in [architecture-overview.md](architecture-overview.md). This guide describes the **target v1 single-VPS deployment** (`(Planned — E05)`). Steps marked **works today** match files on `main`. Steps marked **blocked** need E05 changes first; see the Known Drift table in [deployment-architecture.md](deployment-architecture.md). Do not expose a production instance until the blocked items are fixed.

## What You Deploy

`postgres` (`timescale/timescaledb:2.15.0-pg16`), `api`, `web`, a one-shot `workers` seed job, and `caddy`. No cache, queue, object store, vector database, or LLM key is needed. Market data comes from Yahoo Finance with no key. Optional keys: `ASTRAEUS_MD_POLYGON_API_KEY`, `ASTRAEUS_MD_ALPACA_API_KEY` and `ASTRAEUS_MD_ALPACA_API_SECRET`, `ASTRAEUS_MD_FRED_API_KEY`.

## 1. Prerequisites

- A Linux VPS with 2–4 vCPU and 4–8 GB RAM (see [infrastructure-evaluation.md](infrastructure-evaluation.md)).
- A domain name pointing at the VPS (A record).
- An SSH key pair.
- A GitHub account with access to the repository's container registry if you deploy prebuilt images.

## 2. Prepare the Server

1. Create a non-root deploy user and disable SSH password login.
2. Enable a firewall that allows only 22, 80, and 443.
3. Install Docker Engine and the Compose plugin.
4. Clone the repository to `/opt/astraeus`.

`scripts/setup-vps.sh` and `scripts/deploy-vps.sh` exist in the repository. Read them before running them; they predate the pivot.

## 3. Configure Secrets

Copy the template and edit it:

```bash
cp infra/docker/.env.prod.example .env.prod
chmod 600 .env.prod
```

Required values:

| Variable | Meaning |
|----------|---------|
| `DOMAIN` | Public hostname served by Caddy |
| `DB_USER`, `DB_PASSWORD` | Postgres credentials (strong, not `astraeus`) |
| `ASTRAEUS_AUTH_JWT_SECRET` | HS256 secret shared with the web app |
| `NEXTAUTH_SECRET` | NextAuth session secret |
| `ASTRAEUS_ENV` | Must be `prod` |
| `ASTRAEUS_AUTH_ENABLED` | Must be `true` |
| `ASTRAEUS_API_FORWARDED_ALLOW_IPS` | Address of the reverse proxy |
| `ASTRAEUS_READ_ONLY_DEMO` | `true` only for a public demo |

Generate secrets with `openssl rand -hex 32`. Never commit `.env.prod`.

Note: `.env.prod` is not listed in `.gitignore` on `main` today. Add it before you create the file, and confirm with `git check-ignore -v .env.prod`.

## 4. Start the Stack

**Blocked until E05:** `compose.prod.yml` sets an invalid environment value, does not run migrations, and the `Caddyfile` does not strip `/api/v1/*` or route `/api/auth/*` to the web app.

After E05 the command is:

```bash
docker compose -f infra/docker/compose.prod.yml --env-file .env.prod up -d
```

Caddy obtains a TLS certificate automatically once DNS resolves to the host.

Migrations (`alembic upgrade head`) must run from `libs/db/`. After E05 the `api` container does this on start.

## 5. Seed Market Data

**Works today** (manual): `make backfill SYMBOLS=SPY,AAPL START=2024-01-01 END=2024-12-31`, which runs `scripts/md-backfill.py`.

Automatic zero-key seeding on first start is `(Planned — E02)`.

## 6. Verify

```bash
curl -fsS https://$DOMAIN/api/v1/healthz     # after E05 path handling
curl -fsS https://$DOMAIN/api/v1/readyz
```

Then check that an unauthenticated request to a non-health route returns `401`:

```bash
curl -i https://$DOMAIN/api/v1/md/runs
```

Expected: `401` with `application/problem+json`. A `200` means auth is not enforced; stop and fix the configuration (`INV-3`).

## 7. Backups

`scripts/backup-db.sh` takes a custom-format `pg_dump` from the `astraeus-postgres-1` container and uploads it with `rclone`. It is **not encrypted** today. Add encryption (for example `age` or `rclone crypt`) and run a restore drill before relying on it. Cron example:

```cron
0 3 * * * /opt/astraeus/scripts/backup-db.sh >> /var/log/astraeus-backup.log 2>&1
```

Restore with `pg_restore`, not `psql`. See [runbooks.md](runbooks.md).

## 8. Public Read-Only Demo

Set `ASTRAEUS_READ_ONLY_DEMO=true`, load only a pre-seeded public dataset, and do not import private holdings into that instance. Mutations return `403` (`INV-7`). Hosting topology is open question `OQ-4`.

## 9. CI/CD

`.github/workflows/ci.yml` runs lint, mypy, `pytest -m unit`, an integration job, `import_audit.py`, and `env-lint.py`. It does not yet run the full test suite or any web checks, and `deploy.yml` does not wait for CI. Closing that gap is E01 Story 3 (`INV-6`). Until then, run the full suite locally before deploying:

```bash
uv run pytest
uv run ruff check . && uv run ruff format --check .
uv run mypy apps libs
cd apps/web && npm ci --legacy-peer-deps && npm test && ./node_modules/.bin/tsc --noEmit --incremental false
```

## 10. Maintenance

- Update by pulling the repository, rebuilding or pulling images, and running `docker compose ... up -d`.
- Rotate `ASTRAEUS_AUTH_JWT_SECRET` and `NEXTAUTH_SECRET` together.
- Check disk usage monthly; dumps and Docker layers grow.

## Pruned / Non-Goals

Redis, object storage, vector search, LLM API keys, splitting the frontend to a separate host, and Kubernetes are `[Pruned / Removed]` from the v1 hosting model. A split frontend would also break the same-origin assumption behind `AD-4`.
