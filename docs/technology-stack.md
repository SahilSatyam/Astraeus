# Technology Stack

Manifest versions verified against `main` (`b759c16`). Target changes from [ADR-0003](adr/0003-full-suite-quant-rag-langgraph-gpu.md) are marked `(Planned — M0..M4)`.

## Runtime & Tooling

| Item | Current on `main` | Target (`ADR-0003`) | Notes |
|---|---|---|---|
| Python | `>=3.14,<3.15` (`.python-version`: `3.14.7`) | **`>=3.13,<3.14`** `(Planned — M0)` | Pinned to 3.13 for stable CUDA PyTorch, spaCy, `sentence-transformers`, `hmmlearn`, and LangGraph wheels (`AD-10`). |
| `uv` | `0.12.17` local / CI; `0.6.0` in Dockerfiles | `0.12.17` everywhere `(Planned — M0)` | Upgrade Dockerfiles in M0. |
| Node.js | 20+ | 20+ | `apps/web` only |
| Local GPU | — | **NVIDIA RTX 4050 (6 GB VRAM)** | Used by `gpu-worker` (FP16) & optional `ollama` profile (`AD-9`). |
| API Container Base | `python:3.14-slim` | `python:3.13-slim` (CPU-only, `<= 800 MB`) | CUDA `torch` excluded from `apps/api`. |

## Pillar 1 — Classical Quantitative Finance

| Package | Declared | Where | Purpose |
|---|---|---|---|
| `numpy`, `scipy`, `cvxpy` | `>=1.26`, `>=1.12`, `>=1.5` | `libs/portfolio` | Convex optimization (`MVO`, `BL`, `CVaR`, `ERC`, `HRP`), risk, attribution |
| `polars` | `>=1.0` | `libs/features` | Feature computation |
| `yfinance`, `exchange-calendars` | `>=0.2.40`, `>=4.5` | `libs/marketdata` | Zero-key default market data & session calendars |
| `hmmlearn`, `scikit-learn` | declared in `libs/regime` | `libs/regime` | Chronological HMM regime detection `(M2)` |

Open-source `cvxpy` solver benchmark (`CLARABEL`, `HIGHS`, `SCS`) resolves in M1 (`AD-7`).

## Pillar 2 — GPU NLP & Hybrid RAG (`gpu-worker`, `M3`)

| Package / Model | Role | Target Hardware | Approx. VRAM |
|---|---|---|---|
| `torch` (CUDA), `transformers`, `sentence-transformers` | Local transformer inference | RTX 4050 (FP16, `gpu-worker` only) | — |
| `ProsusAI/finbert` | Financial sentiment | RTX 4050 FP16 | ~0.45 GB |
| `BAAI/bge-base-en-v1.5` | 768-d dense embeddings (`pgvector`) | RTX 4050 FP16 | ~0.25 GB |
| `BAAI/bge-reranker-base` | Cross-encoder reranker (top-20 → top-5) | RTX 4050 FP16 | ~0.55 GB |
| `spacy` (`en_core_web_sm`), `beautifulsoup4`, `lxml`, `tiktoken` | Cleaning, chunking, NER, entity linking | CPU | 0 GB |
| **`pgvector`** (inside `timescale/timescaledb-ha:pg16`) | HNSW cosine vector index + Postgres FTS GIN | Postgres | — |

## Pillar 3 — Multi-Agent Orchestration (`M4`)

| Package | Role | Notes |
|---|---|---|
| **`langgraph`** `(Planned — M4)` | Stateful bounded multi-agent graph | Selected over CrewAI & A2A (`AD-8`). |
| **`langgraph-checkpoint-postgres`** `(Planned — M4)` | Durable graph checkpoints (`PostgresSaver`) | Reuses PostgreSQL — no Redis needed. |
| `langchain-core` `(Planned — M4)` | Thin tool/message primitives only | Avoid bloated legacy LangChain chains. |
| `anthropic`, `openai`, optional `ollama` HTTP client | Pluggable `LLMProvider` | Local 3B–4B Q4_K_M on RTX 4050, cloud API, or CI `replay` fixtures. |

## Core Backend `[Current / Live]`

`fastapi>=0.115`, `uvicorn[standard]>=0.30`, `orjson>=3.10`, `httpx>=0.27`, `sqlalchemy[asyncio]>=2.0`, `alembic`, `pydantic>=2.7`, `pydantic-settings>=2.3`, `python-jose[cryptography]`, `structlog>=24.1`, `prometheus-fastapi-instrumentator>=7.0`, `opentelemetry-*` (`>=0.46b0` / `>=1.25`).

## Frontend (`apps/web/package.json` on `main`)

| Package | Declared | Note |
|---|---|---|
| `next` | `16.5.1` | Updated from `16.4.6` (`e57db65`) |
| `react`, `react-dom` | `19.3.1` | |
| `typescript` (dev) | `^5.9.3` | Pinned per [ADR-0001](adr/0001-web-tooling-and-jose-jwt.md) |
| `tailwindcss`, `@tailwindcss/postcss` | `^4` | |
| `next-auth` | `^4.24.15` | Legacy v4; requires `--legacy-peer-deps` |
| `jose` | `^4.15.9` | Direct dep ([ADR-0001](adr/0001-web-tooling-and-jose-jwt.md)); signs BFF JWTs |
| `@tanstack/react-query`, `@tanstack/react-table`, `@tanstack/react-virtual` | `^5.108.4`, `^9.3.1`, `^3.14.34` | |
| `zustand`, `zod`, `react-hook-form`, `@hookform/resolvers` | `^5.1.0`, `^4.6.7`, `^7.93.0`, `^7.0.10` | |
| `echarts`, `echarts-for-react`, `lightweight-charts` | `^6.1.0`, `^3.1.0`, `^5.3.0` | `lightweight-charts` v5: use `chart.addSeries(...)` |
| `cmdk`, `dompurify` | `^1.1.1`, `^3.5.1` | |
| `vitest`, `vite` (dev) | `^5.1.2`, `^8` | `vite` bumped `^7` → `^8` (`9ce91e8`; see ADR-0001 post-decision note) |
| `@playwright/test`, `playwright` | `^1.66.0`, `^1.65.2` | |
| `eslint`, `eslint-config-next` | `^10`, `16.5.1` | |
| `storybook`, `@storybook/nextjs` | `^11.0.5` | Addons `@8.6.14` |

## Quality Tooling

`ruff>=0.17.6`, `mypy>=2.4.1` (target: expand strictness as packages are repaired), `pytest>=9.2.0`, `pytest-asyncio>=1.5.0`, `pytest-cov>=7.1.0`, `hypothesis>=6.170.27`. Always invoke via `uv run` (`uv run pytest` for full suite, not `make test`).

## Infrastructure & CI

| Component | Target | Status |
|---|---|---|
| PostgreSQL + TimescaleDB + `pgvector` | `timescale/timescaledb-ha:pg16` | Used in CI; Compose switch `(Planned — M0)` |
| Caddy | `caddy:2-alpine` | Config fixes `(Planned — M5)` |
| Prometheus, Grafana, Jaeger | Optional `obs` profile | Dev compose today |
| GitHub Actions | `ci.yml`, `deploy.yml`, `docker.yml`, `adr-check.yml`, `infra-lint.yml` | Full pytest + web checks + `deploy.yml` CI gate `(Planned — M0)` |

## Pruned / Non-Goals `[Pruned / Removed]`

- `bertopic`, `hdbscan`, `umap-learn` (`libs/nlp` `topics` extra)
- `redis`, `minio`, `celery`
- `crewai`, A2A protocol
- Kubernetes, Kafka, Redpanda
- Broker/OMS SDKs (`INV-1`)
