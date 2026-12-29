# Database Guide

Status tags are defined in [architecture-overview.md](architecture-overview.md).

## Engine & Image (`AD-2`)

| Item | Value |
|---|---|
| Target image `(Planned — M0)` | **`timescale/timescaledb-ha:pg16`** — ships PostgreSQL 16, **TimescaleDB**, and **`pgvector`** natively (already used by `.github/workflows/ci.yml`). |
| Current Compose image `[Current / Live]` | `timescale/timescaledb:2.15.0-pg16` (missing `pgvector`; `Dockerfile.postgres-cloud` manually compiles `pgvector v0.8.0`). Consolidate to `timescaledb-ha:pg16` in M0. |
| Extensions | `timescaledb`, `pg_stat_statements`, **`vector`** (`pgvector` HNSW index for 768-d `bge-base-en-v1.5` embeddings). |
| Runtime driver | SQLAlchemy 2.0 async with `asyncpg` |
| Migrations | Alembic async in `libs/db/astraeus_db/migrations/versions/` |
| Pool defaults | `ASTRAEUS_DB_POOL_SIZE=10`, `ASTRAEUS_DB_POOL_MAX_OVERFLOW=20`, `ASTRAEUS_DB_POOL_TIMEOUT_SECONDS=30` |

> **Important correction on `202605291600_phase5_altdata_nlp.py`:** That migration checks `pg_available_extensions WHERE name = 'vector'` before creating the extension and HNSW index. On `timescale/timescaledb:2.15.0-pg16` it does **not** crash — instead it **silently skips** the vector column/HNSW index, quietly degrading hybrid RAG to BM25-only. Switching Compose files to `timescale/timescaledb-ha:pg16` (and asserting `vector` is installed in M0) eliminates this silent failure mode.

`infra/docker/postgres/init.sql` also creates `astraeus_research`; no active code uses it — remove or document in M0. Outside `local`, startup refuses the default database password.

## Running Migrations

Always run Alembic from `libs/db/`, never the repository root:

```bash
cd libs/db
uv run alembic upgrade head
uv run alembic downgrade -1
```

Shortcuts: `make migrate`, `make downgrade`, `make revision MSG="add foo"`. Automatic migration on `api` startup in production Compose is `(Planned — M5)`.

## Bitemporal & Vector Indexing Rules (`INV-2`)

- Store all timestamps as `UTC TIMESTAMPTZ`.
- Pair `event_ts` with `knowledge_ts` on **market bars, features, universes, and filing/news documents**. Exclude rows where `knowledge_ts > as_of`.
- Never overwrite SEC filing `available_at` / `knowledge_ts` with `now()`.
- Index time-series hypertables on `(symbol, ts)` and PIT `knowledge_ts`.
- On `document_chunk`, maintain **both** GIN full-text index (`to_tsvector('english', text)`) for BM25/FTS **and** HNSW cosine index (`vector_cosine_ops`) on `embedding` (`vector(768)` matching `BAAI/bge-base-en-v1.5`).

## Schema Inventory `[Current / Live]` (from `libs/db/.../versions/`)

| Migration | Tables | Pillar / Disposition |
|---|---|---|
| `202605271200_phase1_market_data` | `instruments`, `market_bars_raw` (hypertable), `market_bars_adjusted` (hypertable), `corporate_actions`, `data_lineage`, `data_gaps`, `outbox` | Quant data (`instruments` vs `security_master` dedup in M1; `outbox` review/prune in M0) |
| `202605281200_continuous_aggregates` | Bar rollups | Quant data |
| `202605291200_ingestion_runs` | `ingestion_runs` | Quant data |
| `202605291300_phase2_feature_store` | `feature_registry`, `feature_materialization_runs`, `universe`, `security_master`, `security_alias` | Quant data (PIT query fixes in M1) |
| `202605291400_phase3_strategy` / `_registry` | `signal_panel` (hypertable), strategy registry | Quant — Backtest `(M2)` |
| `202605291500_phase4_portfolio_risk` | `target_portfolios`, `portfolio_weights`, `risk_reports`, `risk_rejections`, `attribution_runs`, `task_runs`, `factor_returns` (hypertable) | Quant — Portfolio/Risk `(M1)` |
| `202605291600_phase5_altdata_nlp` | documents, `document_chunk` (FTS + `pgvector` HNSW), `entity_mention`, topics | NLP/RAG `(M3)` (drop topic tables in M0; fix `entity_mention` population & `doc_id`/`chunk_id` join in M3) |
| `202605311200_phase6_agent_runtime` | agent run/step tables | Multi-Agent `(M4)` (reconcile with LangGraph `PostgresSaver` checkpoint tables) |
| `202605311300_phase7_recommender` | recommender/approval tables | `[Pruned / Removed]` — drop migration/tables in M0 |

## Planned Schema Additions `(Planned — M1..M4)`

- **M1 (Portfolio Studio):** `portfolio_holdings`, `optimization_runs` (objective, constraints JSON, raw solver status, duals, weights only when `optimal`), `risk_tearsheets` (or reconciled onto existing phase 4 tables).
- **M2 (Backtest & Regime):** `backtest_runs` (params, NAV ledger, costs, corrected PSR/DSR), `regime_snapshots` (chronological HMM posteriors & labels).
- **M3 (GPU Queue & RAG Evals):**
  - `document_chunk.embedding` locked to **`vector(768)`** (`BAAI/bge-base-en-v1.5`, single canonical dimension; replaces legacy `384-d` default).
  - **`gpu_jobs`** PostgreSQL queue table (`id`, `job_type` [`edgar_ingest | embed_batch | sentiment_batch | rag_eval`], `status` [`queued | running | completed | failed | dead`], `payload_json`, `attempts`, `max_attempts`, `lease_expires_at`, `locked_by`, `error_detail`, `created_at`, `updated_at`), claimed atomically via `SELECT ... FOR UPDATE SKIP LOCKED` — replaces Redis/Celery (`AD-2`, `AD-9`).
  - `rag_eval_runs` (corpus version, Recall@k, MRR, citation faithfulness — linked from reproducible eval script).
- **M4 (LangGraph):** LangGraph **`PostgresSaver`** tables (`checkpoints`, `checkpoint_blobs`, `checkpoint_writes`) via `langgraph-checkpoint-postgres`, linked by `thread_id` to `agent_runs`.
- **Auth (Single-Operator Credentials):** Explicitly define operator login persistence / env-hashed credential bootstrap in M0 (currently missing from schema docs; see [security-architecture.md](security-architecture.md)).

## Backups

`scripts/backup-db.sh` runs `pg_dump -Fc` inside `astraeus-postgres-1` and uploads via `rclone`. Restore with `pg_restore`, not `psql`. Dumps are **not encrypted today**; adding encryption (`age` or `rclone crypt`) and a verified restore drill is `(Planned — M5)`. See [runbooks.md](runbooks.md).
