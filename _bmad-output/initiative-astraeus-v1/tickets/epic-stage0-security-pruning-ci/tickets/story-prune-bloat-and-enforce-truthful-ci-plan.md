---
title: 'Prune dead execution/CUDA bloat and enforce truthful CI'
type: feature
ticket: '3'
created: '2026-12-06'
status: draft
baseline_revision: '8c3baae4d58f097199f37c22d515327d8a434410'
route: full
route_source: auto
risk: medium
review: ''
review_source: ''
lenses_ran: []
review_loop_iteration: 0
context:
  - _bmad-output/initiative-astraeus-v1/arch-spine-astraeus-v1/arch-spine-astraeus-v1.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** E01-REQ-16, E01-REQ-17, E01-REQ-18, E01-REQ-19, E01-REQ-20, INV-1, INV-6, OKR-3, OKR-4, OKR-6

**Problem:** Dead execution/multi-agent libraries (`libs/recommender`, `libs/agent_runtime`, `libs/ensemble`), dead API routers, `TopicModeler`/`StreamingWorker`/`OutboxRelay`, and `graphify-out/` bloat the repo; `apps/api` and `libs/portfolio` pull CUDA `torch` and `celery`; Dockerfiles pin `uv:0.6.0` with no root `.dockerignore`; `libs/config` crashes `prod` on default MinIO secret; `import_audit.py` and `env-lint.py` miss retained packages; `README.md` is stale; and CI skips ~700 retained Python tests plus all Web checks while `deploy.yml` runs ungated.

**Approach:** Delete the dead libraries, routers, worker tasks, and `graphify-out/`; decouple `rag`/`nlp`/`altdata`/`entities`/`celery` from core `apps/api` and `libs/portfolio`; upgrade Dockerfiles to `uv:0.12.17` with root `.dockerignore` and CI image-size check (`<= 800 MB`); remove `MinIOSettings`/`RedisSettings` default-secret blocks from `Settings`; expand `import_audit.py`, `env-lint.py`, and staged `mypy` strictness; align `README.md`; and gate `deploy.yml` on full retained Python + Web CI.

## Boundaries & Constraints

**Always:** `INV-1` (strict analysis-only boundary across all retained `apps/` and `libs/`), `INV-6` (CI blocks `deploy.yml` when `OKR-3` or `OKR-4` fails), `AD-1` (preserve surviving `astraeus_*` package import names). Keep optional `libs/{altdata,nlp,rag,entities}` decoupled as non-core, and retain `E02`–`E04` math/PIT regression tests (tracking known `E03` failures via `xfail`, never deleting them).

**Never:** Do not rename surviving `astraeus_*` packages (`AD-1`), fix `libs/marketdata`/`libs/portfolio`/`libs/strategy` math logic (`E02`–`E04`), overhaul `infra/docker/compose.yml` or `Caddyfile` (`E05`), or alter `1.1`/`1.2` auth/BFF contracts except updating route/rate-limit tests whose deleted routes (`/reco`, `/agents`, `/hitl`, `/rag`, `/altdata`) are pruned here.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|---------------|----------------------------|----------------|
| E01-REQ-16 | Dead code & router pruning | Inspect `apps/api`, `apps/workers`, `libs/`, `graphify-out/` | Deleted libs, routers, `TopicModeler`, `StreamingWorker`, `OutboxRelay`, `graphify-out/` absent | Deleted routes return `404` |
| E01-REQ-17 | Core dependency tree | `uv tree --package astraeus-api` & `libs/portfolio/pyproject.toml` | `torch`, `transformers`, `celery`, `rag/nlp/altdata/entities` absent | Fails if transitive AI/celery remains |
| E01-REQ-18 / OKR-6 | Slim API container build | Build `apps/api/Dockerfile` with `uv:0.12.17` & `.dockerignore` | Multi-stage image builds cleanly at `<= 800 MB` compressed | CI fails if size `> 800 MB` |
| E01-REQ-19 / INV-6 / OKR-4 | Retained CI & deploy gate | Push/PR runs `ci.yml` + `deploy.yml` | `ruff`, staged `mypy`, full retained `pytest`, and Web (`vitest`, `eslint`, `tsc`, `next build`) pass | Any failure blocks `deploy.yml` |
| E01-REQ-20 / OKR-3 | Prod config & truth audits | Boot `Settings(env=Environment.PROD, db=...)` without MinIO/Redis keys; run `import_audit.py` & `env-lint.py` | Boots cleanly; `import_audit.py` scans all retained `apps/` + `libs/` and exits `0`; `env-lint.py` exits `0`; `README.md` accurate | Audit/lint exits `1` on drift or broker import |

</frozen-after-approval>

## Code Map

- `libs/{recommender,agent_runtime,ensemble}/`, `graphify-out/` -- Delete entire directories (`E01-REQ-16`).
- `apps/api/astraeus_api/routes/{agents,hitl,recommender,rag,altdata}.py` -- Delete dead routers; update `routes/__init__.py` & `app.py` to mount only `health`, `marketdata`, `features`.
- `apps/api/astraeus_api/rate_limit.py` (L13–69) -- Drop `/agents/runs` & `/reco/replay`; key `"/md/replay"` (`ASTRAEUS_RATE_LIMIT_MD_REPLAY`, default `5`) so `test_security_and_routes.py` & `test_rate_limit.py` verify rate-limit ordering on surviving routes.
- `apps/workers/astraeus_workers/{streaming,topic_refit}.py`, `libs/marketdata/astraeus_marketdata/outbox_relay.py`, `libs/nlp/astraeus_nlp/topic.py`, `libs/altdata/astraeus_altdata/topic_refit.py` -- Delete `StreamingWorker`, `OutboxRelay`, `TopicModeler`; update `apps/workers/astraeus_workers/main.py` to run `_nightly_scheduler` only; drop `topic-batch-worker` from `infra/docker/compose.phase5.yml`.
- `apps/api/pyproject.toml`, `libs/portfolio/pyproject.toml`, `pyproject.toml`, `uv.lock` -- Remove `astraeus-rag`/`astraeus-agent-runtime` from `apps/api`, `celery` from `libs/portfolio`; drop deleted workspace sources and add `[project.optional-dependencies] ai` in root `pyproject.toml`; enable `strict=true` on `astraeus_api.*`, `astraeus_contracts.*`, `astraeus_marketdata.*`, `astraeus_regime.*` (fixing 2 `dict[str, Any]` annotations in `libs/contracts/astraeus_contracts/portfolio.py:120,211` and 2 `len()` types in `apps/api/astraeus_api/routes/marketdata.py:217,534`); re-lock `uv.lock`.
- `apps/api/Dockerfile`, `apps/workers/Dockerfile`, `.dockerignore` (new), `infra/docker/compose.prod.yml` -- Upgrade Dockerfiles from `uv:0.6.0` to `0.12.17`, add `libpq5` to `workers` runtime, add root `.dockerignore`, fix `ASTRAEUS_ENV: prod` in `compose.prod.yml`.
- `libs/config/astraeus_config/{base.py,__init__.py}`, `.env.example`, `apps/workers/astraeus_workers/{altdata_ingest,nlp_worker}.py` -- Remove `redis`/`minio` fields and `_DEFAULT_MINIO_SECRET` validation from `Settings` (keep `MinIOSettings` standalone for optional altdata scripts); update `libs/config/tests/unit/test_settings.py`, `apps/api/tests/conftest.py`, `apps/api/tests/unit/test_security_and_routes.py`.
- `scripts/import_audit.py`, `scripts/env-lint.py`, `Makefile`, `README.md`, `docs/adr/0002-prune-dead-modules-and-decouple-ai-deps.md` -- Expand `import_audit.py` to all `apps/` and `libs/`; update `env-lint.py` to validate `Settings`, `AuthSettings`, and `MarketDataSettings`; update `Makefile` (`test`, `dev`, `prod*`, `import-audit`) and `README.md`.
- `.github/workflows/{ci,deploy,docker}.yml` -- Add `workflow_call` + Web CI (`vitest`, `eslint`, `tsc`, `next build`) + full retained `pytest` (`-m "not integration and not e2e"`) + API Docker `<= 800 MB` size gate in `ci.yml`/`docker.yml`; make `deploy.yml` call `ci.yml` (`needs: ci`) before `build`/`deploy`.
- `libs/portfolio/tests/{property/test_cvar_optimality.py,unit/test_black_litterman.py}` -- Mark the two existing `E03` failures (`test_cvar_optimizer_beats_equal_weight`, `test_well_conditioned_views_no_warning`) `@pytest.mark.xfail(strict=False, reason="Tracked for E03 ...")`.

## Tasks & Acceptance

**Execution:**
- [ ] `libs/{recommender,agent_runtime,ensemble}/`, `graphify-out/`, `apps/api/astraeus_api/{routes/*,app.py,rate_limit.py}`, `apps/workers/astraeus_workers/{main,streaming,topic_refit}.py`, `libs/marketdata/astraeus_marketdata/outbox_relay.py`, `libs/{nlp/astraeus_nlp/topic,altdata/astraeus_altdata/topic_refit}.py`, `infra/docker/compose.phase5.yml` -- Delete dead modules, routers, workers, and `graphify-out/`; update `app.py`, `routes/__init__.py`, `rate_limit.py`, and `workers/main.py` -- Eliminates dead code and execution bloat (`E01-REQ-16`).
- [ ] `apps/api/pyproject.toml`, `libs/portfolio/pyproject.toml`, `pyproject.toml`, `uv.lock`, `libs/contracts/astraeus_contracts/portfolio.py`, `apps/api/astraeus_api/routes/marketdata.py`, `docs/adr/0002-prune-dead-modules-and-decouple-ai-deps.md` -- Decouple AI/CUDA and `celery` from core packages, tighten `mypy` overrides (`apps/api`, `contracts`, `marketdata`, `regime`), re-lock `uv.lock`, and record ADR-0002 -- Removes CUDA/`celery` from core installs (`E01-REQ-17`, `E01-REQ-19`).
- [ ] `.dockerignore`, `apps/api/Dockerfile`, `apps/workers/Dockerfile`, `infra/docker/compose.prod.yml` -- Add root `.dockerignore`, bump `uv:0.12.17`, fix `ASTRAEUS_ENV: prod` in `compose.prod.yml` -- Shrinks build context and fixes py3.14 image build (`E01-REQ-18`).
- [ ] `libs/config/astraeus_config/{base.py,__init__.py}`, `apps/workers/astraeus_workers/{altdata_ingest,nlp_worker}.py`, `.env.example`, `scripts/{import_audit,env-lint}.py`, `Makefile`, `README.md` -- Remove `Settings` MinIO/Redis secret crash, scan all retained `apps/` + `libs/` in `import_audit.py`, check `Settings`+`AuthSettings`+`MarketDataSettings` in `env-lint.py`, align `Makefile` & `README.md` -- Truthful config, audits, and docs (`E01-REQ-20`).
- [ ] `.github/workflows/{ci,deploy,docker}.yml` -- Sync retained core packages in `ci.yml`, run full retained `pytest`, add `web` job, add API image `<= 800 MB` check, and gate `deploy.yml` on `ci.yml` via `workflow_call` -- Enforces `INV-6` (`E01-REQ-18`, `E01-REQ-19`).
- [ ] `libs/config/tests/unit/test_settings.py`, `apps/api/tests/{conftest,unit/test_rate_limit,unit/test_security_and_routes}.py`, `libs/portfolio/tests/{property/test_cvar_optimality,unit/test_black_litterman}.py` -- Update config/route/rate-limit tests for pruned modules and `POST /md/replay`; mark pre-existing `E03` portfolio regressions `xfail(strict=False)` -- Proves every matrix row (`E01-REQ-16`–`E01-REQ-20`).

**Acceptance Criteria:**
- E01-REQ-16: WHEN inspecting the repo and OpenAPI schema, `libs/{recommender,agent_runtime,ensemble}`, `graphify-out/`, `TopicModeler`, `StreamingWorker`, `OutboxRelay`, and `/agents`/`/hitl`/`/reco`/`/rag`/`/altdata` routers shall be absent.
- E01-REQ-17: WHEN running `uv tree --package astraeus-api` and inspecting `libs/portfolio/pyproject.toml`, `torch`, `transformers`, `celery`, `rag`, `nlp`, `altdata`, and `entities` shall be absent from core installs.
- E01-REQ-18: WHEN building `apps/api/Dockerfile`, it shall use `uv:0.12.17` with root `.dockerignore` and compressed size `<= 800 MB` enforced in CI.
- E01-REQ-19: WHEN `ci.yml` runs on a PR or `deploy.yml` runs on `main`, `ruff`, staged `mypy`, full retained `pytest`, `import_audit.py`, `env-lint.py`, and `apps/web` checks (`vitest`, `eslint`, `tsc`, `next build`) shall pass and gate deployment.
- E01-REQ-20: WHEN `Settings(env=Environment.PROD, db=...)` boots without MinIO/Redis keys, startup shall succeed, `import_audit.py` and `env-lint.py` shall exit `0`, and `README.md` shall describe only implemented core capabilities and ports (`3000`/`8000`).

## Implementation Notes

## Plan Change Log

## Review Triage Log

## Design Notes

- **Optional AI packages (`pyproject.toml`, `ci.yml`):** Keep `libs/{altdata,nlp,rag,entities}` in the repo behind `[project.optional-dependencies] ai` (`AD-1`, `OQ-1` parked post-`E05`), while `apps/api/pyproject.toml` drops them and `ci.yml` syncs retained core packages explicitly instead of `--all-packages` so CI avoids downloading CUDA `torch`.
- **Tracking `E03` math/logging failures:** Full retained `pytest` surfaced `test_cvar_optimizer_beats_equal_weight` (CLARABEL CVaR > equal-weight on sparse scenario matrix) and `test_well_conditioned_views_no_warning` (`black_litterman.py:285` logs `condition_number: Infinity` exposed once `apps/api` configures `structlog` -> stdlib logging). Per `E01` boundaries, track both with `@pytest.mark.xfail(strict=False, reason=...)` rather than editing `libs/portfolio` math or deleting tests.
- **Compressed Docker image size gate (`ci.yml`/`docker.yml`):** Local workspace lacks `docker` CLI, so verify `<= 800 MB` via `docker save ghcr.io/.../astraeus-api:... | gzip -c | wc -c` (`<= 838860800`) in CI/docker workflow alongside `uv sync --no-dev --package astraeus-api` locally.

## Verification

**Commands:**
- `uv tree --offline --package astraeus-api` -- expected: zero `torch`, `transformers`, `celery`, `astraeus-rag/nlp/altdata/entities/agent-runtime`
- `uv run --offline pytest apps/api apps/workers libs/auth libs/config libs/contracts libs/db libs/domain libs/features libs/marketdata libs/observability libs/portfolio libs/regime libs/strategy libs/universe -m "not integration and not e2e"` -- expected: exit `0` (`0` unexpected failures)
- `uv run --offline ruff check . && uv run --offline ruff format --check .` -- expected: exit `0`
- `uv run --offline mypy apps libs/auth libs/config libs/contracts libs/db libs/domain libs/features libs/marketdata libs/observability libs/portfolio libs/regime libs/strategy libs/universe` -- expected: `Success: no issues found`
- `uv run --offline python scripts/import_audit.py && uv run --offline python scripts/env-lint.py` -- expected: exit `0`
- `cd apps/web && npm test && npm run lint && ./node_modules/.bin/tsc --noEmit --incremental false && npm run build` -- expected: all 4 exit `0`

**Manual checks (if no CLI):**
- Inspect `.github/workflows/{ci,deploy,docker}.yml`, `apps/api/Dockerfile`, `apps/workers/Dockerfile`, `.dockerignore`, and `README.md` to confirm `uv:0.12.17`, `800 MB` CI gate, `deploy.yml` `needs: ci`, and truthful `README.md` (note: local host has no `docker` binary; Docker build + `<= 800 MB` runtime size verified in GitHub Actions).
