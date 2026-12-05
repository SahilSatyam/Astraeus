---
id: 3
type: story
title: "Prune dead execution/CUDA bloat and enforce truthful CI"
parent: epic-stage0-security-pruning-ci
covers:
  - E01-REQ-16
  - E01-REQ-17
  - E01-REQ-18
  - E01-REQ-19
  - E01-REQ-20
okrs:
  - OKR-3
  - OKR-4
  - OKR-6
invariants:
  - INV-1
  - INV-6
context:
  - _bmad-output/initiative-astraeus-v1/arch-spine-astraeus-v1/arch-spine-astraeus-v1.md
after:
  - 1
  - 2
refined: true
hitl: false
risk: medium
---

# Prune dead execution/CUDA bloat and enforce truthful CI

## Description

Consuming Story 1's hardened API wiring and Story 2's repaired Web checks, deletes dead execution/agent/CUDA modules, upgrades Dockerfiles to `uv 0.12.17` with `.dockerignore`, updates `import_audit.py`/`env-lint.py`/`README.md`, and gates `deploy.yml` on full retained Python and Web CI (`AD-1`, `AD-2`).

## Requirements

- **E01-REQ-16 — Prune Dead Execution and Worker Modules:** `Repository Cleanup` shall delete `recommender`, `agent_runtime`, `ensemble`, `TopicModeler`, `StreamingWorker`, `OutboxRelay`, `graphify-out/`, and dead routers.
- **E01-REQ-17 — Decouple Core CUDA Dependencies:** `apps/api` and `libs/portfolio` shall remove `rag`, `nlp`, `altdata`, `entities`, and `celery` from core installs.
- **E01-REQ-18 (OKR-6) — Slim API Container Build:** `apps/api` Dockerfile shall build with `uv 0.12.17` and root `.dockerignore` at `800 MB` or less compressed.
- **E01-REQ-19 (OKR-4) — Full Retained CI and Deploy Gate:** WHEN a pull request runs, `GitHub Actions CI` shall pass `ruff`, retained `pytest`, and Web checks before `deploy.yml` executes.
- **E01-REQ-20 (OKR-3) — Config Cleanup and Truth Audits:** `libs/config` shall drop MinIO/Redis secret crashes while `import_audit.py`, `env-lint.py`, and `README.md` pass truth checks.

## Invariants & Boundaries

- Binding invariants: `INV-1` (Strict Analysis-Only Boundary), `INV-6` (Verification Gate Floor).
- Must not change: Surviving `astraeus_*` package import names (`AD-1`) or delete `E02`–`E04` math/PIT regression tests (track expected failures until owning epics close).

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E01-REQ-16 | Inspect `apps/api`, `apps/workers`, `libs/`, and `uv.lock` | Deleted modules, workers, `graphify-out/`, and dead routers absent | `uv sync` + tree check |
| E01-REQ-17 | Inspect core `apps/api` and `libs/portfolio` dependencies | `torch`, `transformers`, `celery`, `rag/nlp/altdata/entities` absent | `uv tree --package astraeus-api` |
| E01-REQ-18 | Build `apps/api` Docker image cleanly | Builds with `uv 0.12.17` and `.dockerignore` at `<= 800 MB` compressed | Docker build + size check |
| E01-REQ-19 | Run CI workflow + simulate failing unit or Web check | Full retained `pytest`, `ruff`, staged `mypy`, and Web checks pass; failure blocks `deploy.yml` | GitHub Actions CI + workflow check |
| E01-REQ-20 | Boot `Settings(env=Environment.PROD)` & run audits | Boots without MinIO/Redis keys; `import_audit` (all retained libs) & `env-lint` exit `0`; `README.md` verified | `pytest` + CLI scripts |

Verify: Running the CI pipeline, `apps/api` Docker build, `import_audit.py`, and `env-lint.py` confirms CUDA-free `<= 800 MB` API images, `deploy.yml` CI gating, and truthful `README.md` capabilities.

## References

- parent — `_bmad-output/initiative-astraeus-v1/tickets/epic-stage0-security-pruning-ci/epic-stage0-security-pruning-ci.md`, section Requirements
- architecture — `_bmad-output/initiative-astraeus-v1/arch-spine-astraeus-v1/arch-spine-astraeus-v1.md`, decisions `AD-1`, `AD-2`, `AD-3`

## Notes

- Assumption: Staged `mypy` strictness (`arch-spine` deferred item) enforces `strict=true` on `apps/api`, `libs/auth`, `libs/contracts`, and `libs/config` in `E01`, while leaving `astraeus_portfolio` and `astraeus_strategy` overrides for `E03`/`E04`.
- Brownfield pointers for `story-plan`: inspect `apps/api/pyproject.toml`, `apps/api/Dockerfile`, `apps/workers/Dockerfile`, `.github/workflows/{ci,deploy}.yml`, `libs/config/astraeus_config/base.py`, `scripts/{import_audit,env-lint}.py`, and `README.md`.
