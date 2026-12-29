# Operational Runbooks

Status tags are defined in [architecture-overview.md](architecture-overview.md).

## 1. Start and Stop

### Local Core Stack (works today)

```bash
make bootstrap
make dev
make ps / make logs / make stop / make down / make clean
cd apps/web && npm ci --legacy-peer-deps && npm run dev
```

### Local GPU & LLM Profiles `(Planned — M3, M4)`

```bash
docker compose --profile gpu up -d gpu-worker      # RTX 4050 FP16 FinBERT, BGE, reranker
docker compose --profile local-llm up -d ollama    # optional 3B-4B Q4_K_M synthesis
```

### Production VPS `(Blocked until M0 + M5)`

```bash
docker compose -f infra/docker/compose.prod.yml --env-file .env.prod up -d
```

Blocked until `compose.prod.yml` replaces invalid `ASTRAEUS_ENV: production` with `prod`, switches Postgres to `timescale/timescaledb-ha:pg16`, adds startup migrations, and `Caddyfile` strips `/api/v1/*` and routes `/api/auth/*` to `web:3000`.

## 2. Health Checks & Migrations

```bash
curl -fsS http://localhost:8000/healthz
curl -fsS http://localhost:8000/readyz
curl -fsS http://localhost:8000/version
curl -fsS http://localhost:8000/metrics | head
cd libs/db && uv run alembic upgrade head
```

## 3. Market Data Seed & Re-Seed (works today)

```bash
make backfill SYMBOLS=SPY,AAPL START=2024-01-01 END=2024-12-31
make replay SOURCE=yahoo START=2024-01-01 END=2024-01-31
```

Inspect `/md/runs`, `/md/gaps`, `/md/lineage`, `/md/dlq`. Yahoo Finance is unofficial and rate-limits periodically; retry with smaller symbol batches.

## 4. GPU NLP & Hybrid RAG Index `(Planned — M3)`

1. Verify GPU visibility: `nvidia-smi` (confirm RTX 4050 6 GB free VRAM).
2. Run sequential EDGAR ingest → spaCy NER (CPU) → FinBERT (FP16) → `bge-base-en-v1.5` (FP16).
3. Verify `pgvector` HNSW index exists: `SELECT extname FROM pg_extension WHERE extname = 'vector';`
4. Run committed eval script and confirm `rag_eval_runs` records `Recall@5`, `MRR`, and faithfulness.

## 5. `cvxpy` Solver & LangGraph Triage `(Planned — M1, M4)`

| Signal | Meaning | Action |
|---|---|---|
| `infeasible` | Constraints conflict | Inspect active constraints & duals; relax `turnover`/`box`/`tracking_error`/`concentration`/`sector` — never expect fallback weights (`INV-5`). |
| `solver_error` / timeout | Hit 3 s solver / 8 s outer budget | Try alternate solver (`CLARABEL`, `HIGHS`, `SCS`), tighten scaling, or use `ledoit_wolf` covariance. |
| `AgentRun.status=refused` | Missing RAG evidence or infeasible quant tool | Inspect `agent_steps` citations — expected `INV-8` behavior. |
| `AgentRun.status=budget_exceeded` | Hit step or token/USD cap | Inspect per-node cost breakdown in `agent_steps`. |
| CUDA OOM in `gpu-worker` | Exceeded 6 GB VRAM | Lower batch size, ensure sequential model loading, verify `torch.cuda.empty_cache()`, avoid 7B+ Ollama models. |

## 6. Backup, Restore & `READ_ONLY_DEMO`

- **Backup:** `scripts/backup-db.sh` runs `pg_dump -Fc` (add `age` or `rclone crypt` encryption in M5 — **unencrypted today**).
- **Restore:** Use `pg_restore`, **never** `psql`:
  ```bash
  docker exec -i astraeus-postgres-1 pg_restore -U astraeus -d astraeus --clean --if-exists < dump.dump
  ```
- **Demo check:** With `ASTRAEUS_READ_ONLY_DEMO=true`, confirm `GET` succeeds for pre-seeded artifacts and `POST /api/v1/md/backfill` returns `403` (`astraeus.api.read_only_demo`).

## 7. Auth Incidents

- **Everything `401`:** Verify `ASTRAEUS_AUTH_JWT_SECRET` matches `web` and `api`, `iss=astraeus`, `aud=astraeus-api`.
- **API exits at startup:** Non-local `ASTRAEUS_ENV` with `ASTRAEUS_AUTH_ENABLED=false` or default secrets.
- **Global `429`:** `ASTRAEUS_API_FORWARDED_ALLOW_IPS` missing proxy address (`AD-3`).
