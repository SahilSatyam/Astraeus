# Operational Runbooks

Status tags are defined in [architecture-overview.md](architecture-overview.md). Commands marked **works today** were checked against `main`. Anything else is `(Planned — E0X)`.

## 1. Start and Stop

### Local development (works today)

```bash
make bootstrap     # copy .env, uv sync, pre-commit
make dev           # build images, up -d --wait, run the init profile, scripts/verify-stack.sh
make ps            # container status
make logs          # tail logs
make stop          # stop, keep volumes
make down          # remove containers, keep volumes
make clean         # remove containers and volumes (destructive)
```

`make dev` builds the `api` and `workers` images and starts the infrastructure services. It does not start the web UI. Run the UI separately:

```bash
cd apps/web && npm ci --legacy-peer-deps && npm run dev
```

After E05, `docker compose up` is the single command and includes `web` (`(Planned — E05)`).

### Production

```bash
docker compose -f infra/docker/compose.prod.yml --env-file .env.prod up -d
```

Blocked until E05: the file uses an invalid `ASTRAEUS_ENV` value and does not run migrations. See [deployment-architecture.md](deployment-architecture.md).

## 2. Health Checks

```bash
curl -fsS http://localhost:8000/healthz     # liveness
curl -fsS http://localhost:8000/readyz      # database connectivity; 503 if down
curl -fsS http://localhost:8000/version
curl -fsS http://localhost:8000/metrics | head
```

## 3. Database Migrations

Run from `libs/db/`, never from the repository root:

```bash
cd libs/db && uv run alembic upgrade head
cd libs/db && uv run alembic downgrade -1
```

## 4. Zero-Key Market Data Seed and Re-Seed

**Works today** (manual, through the existing backfill script):

```bash
make backfill SYMBOLS=SPY,AAPL START=2024-01-01 END=2024-12-31
make replay SOURCE=yahoo START=2024-01-01 END=2024-01-31
```

**API alternative:** `POST /md/backfill` and `POST /md/replay` need an `OPERATOR` or `SERVICE` token.

**Inspect results:** `GET /md/runs`, `/md/gaps`, `/md/lineage`, `/md/dlq`, or the web `/data-health` page.

**Re-seed procedure**

1. Check `GET /md/gaps` for the missing sessions.
2. Re-run the backfill for the affected symbols and date range. Each run records a SHA-256 payload hash in `data_lineage`; confirm in `/md/lineage` that the re-run replaced or added the expected rows.
3. If `/md/dlq` has entries, inspect the reason (usually a malformed or rate-limited Yahoo response), fix, and replay.
4. Confirm the gap is closed.

Yahoo Finance is an unofficial source. Rate limits and schema changes break it periodically. Expect to retry with a smaller symbol list or a later time.

One-shot automatic seeding on startup is `(Planned — E02)`.

## 5. Backup and Restore

### Backup

`scripts/backup-db.sh` runs `pg_dump -Fc` in the `astraeus-postgres-1` container, uploads with `rclone`, and prunes remote files older than 30 days. The dump is **unencrypted** today. Encryption `(Planned — E05)`.

### Restore

Custom-format dumps need `pg_restore`:

```bash
rclone copy hetzner-s3:astraeus-backups/daily/astraeus-YYYYMMDD-HHMMSS.dump /tmp/
docker exec -i astraeus-postgres-1 pg_restore -U astraeus -d astraeus --clean --if-exists < /tmp/astraeus-YYYYMMDD-HHMMSS.dump
```

If you pass the file as a path inside the container, copy it in first with `docker cp`.

### Restore drill (run quarterly, `(Planned — E05)` as a scripted check)

1. Start a throwaway Postgres container from the same image.
2. Restore the latest dump into it with `pg_restore`.
3. Run `cd libs/db && uv run alembic current` against it and confirm it matches `head`.
4. Query row counts for `market_bars_adjusted` and `data_lineage` and compare with production.
5. Delete the throwaway container.

## 6. `READ_ONLY_DEMO` Toggle and Verification

1. Set `ASTRAEUS_READ_ONLY_DEMO=true` in `.env.prod` and restart `api` and `web`.
2. Verify reads work: `curl -i https://$DOMAIN/api/v1/md/bars?...` returns `200`.
3. Verify writes are blocked:

```bash
curl -i -X POST https://$DOMAIN/api/v1/md/backfill
```

Expected: `403` with `application/problem+json` and `code: astraeus.api.read_only_demo` (`INV-7`).
4. Health paths stay open.
5. To leave demo mode, unset the variable and restart.

## 7. `cvxpy` Solve Timeout and Infeasibility Triage `(Planned — E03)`

These routes do not exist yet. The rules below are the E03 design.

| Response | Meaning | Action |
|----------|---------|--------|
| `optimal` | Solver found a solution | Use the weights |
| `infeasible` | Constraints cannot all hold | Read the returned raw status and active constraint groups. Relax the likely culprits first: `turnover`, `box`, `tracking_error`, `concentration`, `sector`. Do not expect fallback weights (`INV-5`). |
| `unbounded` | Objective has no bound | Add a budget or `box` constraint |
| `solver_error` | Solver failed or hit the budget | Retry with a looser tolerance, fewer constraints, or a different open-source solver (`CLARABEL`, `HIGHS`, `SCS`, `OQ-5`). Solves run under a 3 s solver limit and an 8 s outer timeout (`AD-7`). |
| `429` | Rate limited | Wait, or raise `ASTRAEUS_RATE_LIMIT_*` for your host |

## 8. Auth Incidents

- **Everything returns `401` in prod:** check that `ASTRAEUS_AUTH_JWT_SECRET` matches between `api` and `web`, and that the BFF token `iss` and `aud` are `astraeus` and `astraeus-api`.
- **API refuses to start:** `ASTRAEUS_ENV` is not `local` and `ASTRAEUS_AUTH_ENABLED=false`, or a default secret is still set.
- **Every user shows the same IP in logs and hits `429` together:** `ASTRAEUS_API_FORWARDED_ALLOW_IPS` does not include the proxy address.

## 9. Disk Space

```bash
docker system df
docker exec astraeus-postgres-1 psql -U astraeus -d astraeus -c "SELECT pg_size_pretty(pg_database_size('astraeus'));"
```

Prune unused images with `docker image prune`. Do not run `docker volume prune` on a production host without a verified backup.

## Pruned / Non-Goals

Runbooks for the cache service, object store, NLP workers, topic refits, stream lag, and broker reconciliation are `[Pruned / Removed]`. They covered components outside the v1 scope.
