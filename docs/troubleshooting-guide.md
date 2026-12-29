# Troubleshooting Guide

Status tags are defined in [architecture-overview.md](architecture-overview.md).

## Quick Diagnostic Tree

- **Startup / DB / Extensions** → check `ASTRAEUS_ENV`, secrets, migrations, `pgvector`
- **401 / 403 / 429** → check JWT secret, `READ_ONLY_DEMO`, `FORWARDED_ALLOW_IPS`
- **Routing / Charts** → check `/api/proxy/*`, Caddy `handle_path`, `lightweight-charts` v5
- **Quant Math / Solver** → check `adjustments.py`, `ledoit_wolf`, `INV-5`, PSR/DSR fixes
- **GPU / RAG / LangGraph** → check RTX 4050 VRAM, `pgvector`, BM25 join, `LLMProvider`
- **Build / CI** → check `uv run`, Python `3.13` migration, `uv:0.6.0` Dockerfiles

## Startup & Database

| Symptom | Cause | Fix |
|---|---|---|
| API refuses to start (`auth disabled`) | Non-local env with `ASTRAEUS_AUTH_ENABLED=false` | Enable auth or set `ASTRAEUS_ENV=local` |
| Validation error on `ASTRAEUS_ENV` | Enum is `local`, `ci`, `staging`, `prod` (`production` invalid) | Use `prod` |
| Hybrid RAG silently returns zero vector hits | `timescale/timescaledb:2.15.0-pg16` lacks `pgvector`; migration `202605291600` skips `vector` when absent | Switch to **`timescale/timescaledb-ha:pg16`** (`M0`, `AD-2`) |
| `relation ... does not exist` | Migrations not applied | `cd libs/db && uv run alembic upgrade head` |

## Auth & Routing

| Symptom | Cause | Fix |
|---|---|---|
| `401` on authenticated browser call | `ASTRAEUS_AUTH_JWT_SECRET` mismatch between `web` and `api` | Align secret; verify `iss=astraeus`, `aud=astraeus-api` |
| `403` `astraeus.api.read_only_demo` | `ASTRAEUS_READ_ONLY_DEMO=true` (`INV-7`) | Expected on public demo; unset locally for writes |
| `429` affecting everyone | Rate limiter sees reverse-proxy IP | Set `ASTRAEUS_API_FORWARDED_ALLOW_IPS` to Caddy IP (`AD-3`) |
| `404` on `/api/v1/*` or NextAuth loops | Current `Caddyfile` omits `handle_path` and routes `/api/auth/*` to API | Fix in `M5` |
| `addCandlestickSeries is not a function` | Removed in `lightweight-charts` v5 | Use `chart.addSeries(...)` |

## Quant, GPU, RAG & LangGraph

| Symptom | Cause | Fix |
|---|---|---|
| Wrong adjusted prices around dividends | Arithmetic dividend subtraction & unadjusted `vwap` | Fix in `M1` |
| `run_factor_attribution` returns zero betas | Known zeroed `_estimate_asset_betas()` defect | Fix in `M1` |
| Huge VaR/CVaR values | Percent-vs-fraction unit mismatch | Fix in `M1` |
| `cvxpy` returns `infeasible` / no weights | Conflicting constraints (`INV-5` never fabricates fallbacks) | Relax `turnover`, `box`, `tracking_error`, `concentration`, or `sector` |
| `CUDA out of memory` on RTX 4050 (6 GB) | Oversized batch or 7B+ LLM co-resident with NLP models | Run FinBERT/BGE/reranker sequentially FP16, free CUDA cache, cap local Ollama at 3B–4B `Q4_K_M` (`AD-9`) |
| `BM25` search returns 0 rows on ticker query | Baseline `_bm25_search` joins `dc.doc_id` vs `em.chunk_id` | Fix join in `M3` |
| Agent run returns 404 after `POST /agents/runs` | Legacy ephemeral in-memory state | Replace with LangGraph + `PostgresSaver` (`M4`, `AD-8`) |
| Agent returns `refused` | Missing RAG evidence or infeasible quant tool | Expected `INV-8` guard — inspect `agent_steps` |

## Build & Tooling

| Symptom | Cause | Fix |
|---|---|---|
| `torch`/`spacy`/ML wheel build fails on Python `3.14` | Pre-M0 workspace still pins `>=3.14,<3.15` | Migrate workspace to **Python `3.13`** (`M0`, `AD-10`) |
| Docker build segfaults | Dockerfiles still pin `uv:0.6.0` | Upgrade to `0.12.17` (`M0`) |
| Core `api` image is multi-GB | `apps/api` still pulls CUDA `torch` transitively | Split into slim CPU `api` + `gpu-worker` (`M0`, `AD-9`) |
| `npm ci` peer conflict | `next-auth@4` + Next `16.5` / React `19.3` | `npm ci --legacy-peer-deps` |
| `vite` / `next` version mismatch with old ADR text | Dependabot bumped `vite` → `^8`, `next` → `16.5.1` | See [technology-stack.md](technology-stack.md) and [ADR-0001](adr/0001-web-tooling-and-jose-jwt.md) post-decision note |
| `make test` passes but full suite fails | `make test` runs only `-m unit` (238/940) | Run `uv run pytest` |
