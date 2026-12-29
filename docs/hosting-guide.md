# Astraeus — Hosting & Deployment Guide

Status tags are defined in [architecture-overview.md](architecture-overview.md). Describes the **target single-VPS `READ_ONLY_DEMO` deployment** (`(Planned — M5)`). Do **not** expose a production instance until the M0 and M5 items in [deployment-architecture.md](deployment-architecture.md) are resolved.

## What Deploys to the VPS (CPU-Only)

`postgres` (`timescale/timescaledb-ha:pg16`), `api` (CPU-only Python `3.13`), `web` (Next.js 16 + BFF), `workers` (market-data seeding), and `caddy` (TLS). **No GPU, Redis, MinIO, or LLM key is required on the VPS.** All showcase runs (quant, backtests, regime, RAG traces, LangGraph transcripts) are generated locally on the **RTX 4050 workstation** and loaded as a pre-seeded snapshot.

## 1. Prerequisites

- Linux VPS (2–4 vCPU, 4–8 GB RAM), DNS A record, SSH key pair.
- Docker Engine + Compose plugin.
- Optional data keys only if running live backfills (`ASTRAEUS_MD_POLYGON_API_KEY`, `ASTRAEUS_MD_ALPACA_API_KEY`/`_SECRET`, `ASTRAEUS_MD_FRED_API_KEY`). Yahoo Finance works with zero keys.

## 2. Server Prep

1. Non-root deploy user, disable SSH password login.
2. Firewall allowing only `22`, `80`, `443`.
3. Install Docker Engine + Compose plugin; clone repo to `/opt/astraeus`.

Review `scripts/setup-vps.sh` and `scripts/deploy-vps.sh` before running — they predate [ADR-0003](adr/0003-full-suite-quant-rag-langgraph-gpu.md).

## 3. Configure Secrets

First verify `.env.prod` is ignored (**missing from `.gitignore` on `main` today — fix in M0!**):

```bash
git check-ignore -v .env.prod   # must match before creating .env.prod
cp infra/docker/.env.prod.example .env.prod
chmod 600 .env.prod
```

Required values: `DOMAIN`, `DB_USER`, `DB_PASSWORD`, `ASTRAEUS_AUTH_JWT_SECRET`, `NEXTAUTH_SECRET`, `ASTRAEUS_ENV=prod` (never `production`), `ASTRAEUS_AUTH_ENABLED=true`, `ASTRAEUS_API_FORWARDED_ALLOW_IPS`, `ASTRAEUS_READ_ONLY_DEMO=true`, and `ASTRAEUS_LLM_PROVIDER=replay`. Generate secrets with `openssl rand -hex 32`.

## 4. Start & Verify (after M0 + M5)

```bash
docker compose -f infra/docker/compose.prod.yml --env-file .env.prod up -d
curl -fsS https://$DOMAIN/api/v1/healthz
curl -fsS https://$DOMAIN/api/v1/readyz
curl -i -X POST https://$DOMAIN/api/v1/md/backfill   # expect 403 astraeus.api.read_only_demo
```

Confirm unauthenticated non-health access returns `401` (`application/problem+json`) when `ASTRAEUS_READ_ONLY_DEMO=false`.

## 5. Seed Showcase Snapshot `(Planned — M5)`

1. On your RTX 4050 workstation, run M1–M4 pipelines (market bars, portfolio/stress tearsheets, backtests/regime, EDGAR GPU NLP/RAG index, LangGraph research runs + evals).
2. Export sanitized `pg_dump -Fc` snapshot (no private holdings, no secrets).
3. Restore onto the VPS with `pg_restore` and verify all read routes in `READ_ONLY_DEMO` mode.

## 6. Backups

`scripts/backup-db.sh` creates `pg_dump -Fc` dumps and uploads via `rclone`. Dumps are **unencrypted today** — add `age` or `rclone crypt` encryption and run a restore drill before storing anything sensitive (`M5`). Restore with `pg_restore`, not `psql`.

## 7. Local GPU Profiles (Workstation Only)

```bash
# Planned — M3 / M4 (after Python 3.13 + compose refactor)
docker compose --profile gpu up -d gpu-worker
docker compose --profile local-llm up -d ollama
```

## 8. Pre-Deploy Verification

Until CI (`ci.yml` / `deploy.yml`) is tightened in M0 (`INV-6`), run locally:

```bash
uv run pytest
uv run ruff check . && uv run ruff format --check .
uv run mypy apps libs
uv run python scripts/import_audit.py && uv run python scripts/env-lint.py
cd apps/web && npm ci --legacy-peer-deps && npm test && npm run lint && ./node_modules/.bin/tsc --noEmit --incremental false && npm run build
```
