# Database Guide

Status tags are defined in [architecture-overview.md](architecture-overview.md).

## Engine

| Item | Value |
|------|-------|
| Server | PostgreSQL 16 with TimescaleDB 2.15, image `timescale/timescaledb:2.15.0-pg16` |
| Extensions enabled at first boot | `timescaledb`, `pg_stat_statements` (`infra/docker/postgres/timescale.sh`) |
| Runtime driver | SQLAlchemy 2.0 async with `asyncpg` |
| Migrations | Alembic, async, in `libs/db/astraeus_db/migrations/versions/` |
| Pool defaults | `ASTRAEUS_DB_POOL_SIZE=10`, `ASTRAEUS_DB_POOL_MAX_OVERFLOW=20`, `ASTRAEUS_DB_POOL_TIMEOUT_SECONDS=30` |
| Connection env vars | `ASTRAEUS_DB_HOST`, `ASTRAEUS_DB_PORT`, `ASTRAEUS_DB_USER`, `ASTRAEUS_DB_PASSWORD`, `ASTRAEUS_DB_NAME` |

`infra/docker/postgres/init.sql` also creates a second database, `astraeus_research`. No v1 code uses it. All application tables live in `astraeus`.

Outside `local`, startup refuses the default database password.

## Running Migrations

Run Alembic from `libs/db/`, never from the repository root:

```bash
cd libs/db
uv run alembic upgrade head
uv run alembic downgrade -1
```

Shortcuts: `make migrate`, `make downgrade`, `make revision MSG="add foo"`.

The dev override compose file runs `alembic upgrade head` before starting `uvicorn`. Running it automatically in the production stack is `(Planned — E05)`; `compose.prod.yml` does not do it today.

## Time and Bitemporal Rules (`INV-2`)

- All market and feature timestamps are stored as UTC `TIMESTAMPTZ`.
- Each fact carries `event_ts` and `knowledge_ts`. A query with an `as_of` must exclude rows where `knowledge_ts > as_of`.
- Corrections are inserted as new rows with a later `knowledge_ts`.
- Index time-series tables on `(symbol, ts)` and any `knowledge_ts` column used by point-in-time filters.

## Schema `[Current / Live]` (from migrations)

| Table | Migration | Purpose |
|-------|-----------|---------|
| `instruments` | `202605271200_phase1_market_data` | Instrument metadata |
| `market_bars_raw` | same | Raw bars. Hypertable on `ts`. |
| `market_bars_adjusted` | same | Adjusted bars. Hypertable on `ts`. |
| `corporate_actions` | same | Splits and dividends |
| `data_lineage` | same | Source, payload SHA-256, run metadata |
| `data_gaps` | same | Detected missing sessions |
| `outbox` | same | Event outbox (to be removed or archived; see Pruned section) |
| `ingestion_runs` | `202605291200_ingestion_runs` | Backfill run tracking |
| continuous aggregates | `202605281200_continuous_aggregates` | Rollups over bars |
| `feature_registry`, `feature_materialization_runs` | `202605291300_phase2_feature_store` | Feature store metadata |
| `universe`, `security_master`, `security_alias` | same | Bitemporal universe and security master |
| `signal_panel` | `202605291400_phase3_strategy` | Signal storage. Hypertable on `ts`. Related to `[Deferred]` strategy code. |
| `target_portfolios`, `portfolio_weights`, `risk_reports`, `risk_rejections`, `attribution_runs`, `task_runs` | `202605291500_phase4_portfolio_risk` | Daily pipeline tables. E03 decides reuse or replacement. |
| `factor_returns` | same | Factor return series. Hypertable on `factor_date`. |

For columns and constraints, read the migration files. They are the source of truth.

## Planned Tables `(Planned — E03)`

`PortfolioHoldings` (with positions), `OptimizationRun` (objective, constraint set, raw solver status, weights only when `optimal`), and `RiskTearsheet`. Table design is deferred to the E03 architecture epic, along with the `instruments` versus `security_master` deduplication in E02.

## Backups

`scripts/backup-db.sh` runs `pg_dump -Fc` inside the `astraeus-postgres-1` container and uploads the dump with `rclone`. Custom-format dumps restore with `pg_restore`, not `psql`. Dumps are not encrypted today; encryption and a verified restore drill are `(Planned — E05)`. See [runbooks.md](runbooks.md).

## Pruned / Non-Goals

| Item | Status | Detail |
|------|--------|--------|
| Vector search extension and embedding tables | `[Pruned / Removed]` | Migration `202605291600_phase5_altdata_nlp` still runs `CREATE EXTENSION IF NOT EXISTS vector`. The `timescale/timescaledb:2.15.0-pg16` image does not ship it, so that migration needs a cleanup before a clean `alembic upgrade head` is reliable on the v1 image. Fix in E01 Story 3. |
| Document, chunk, entity-mention, and topic tables | `[Pruned / Removed]` | Same migration |
| Agent-runtime tables | `[Pruned / Removed]` | `202605311200_phase6_agent_runtime` |
| Recommender tables | `[Pruned / Removed]` | `202605311300_phase7_recommender` |
| Outbox table and relay | `[Pruned / Removed]` | Streaming is `[Deferred]` (`OQ-2`) |
