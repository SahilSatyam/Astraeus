# Contributing to Astraeus

Astraeus is a solo engineering showcase ([ADR-0003](docs/adr/0003-full-suite-quant-rag-langgraph-gpu.md)), and the conventions below apply to all changes and AI-assisted commits.

## Workflow

- Work on feature branches off `main` and **squash merge**.
- Check `AGENTS.md`, `docs/architecture-overview.md`, and `docs/adr/0003-full-suite-quant-rag-langgraph-gpu.md` before changing cross-pillar seams.
- Before merging, run:
  ```bash
  uv run ruff check . && uv run ruff format --check .
  uv run mypy apps libs
  uv run python scripts/import_audit.py
  uv run python scripts/env-lint.py
  uv run pytest                        # full suite (`make test` only runs `-m unit`)
  ```
  And in `apps/web/`:
  ```bash
  npm ci --legacy-peer-deps && npm test && npm run lint && ./node_modules/.bin/tsc --noEmit --incremental false && npm run build
  ```
- An ADR under `docs/adr/NNNN-*.md` (start from [`docs/adr/0000-template.md`](docs/adr/0000-template.md), enforced by `.github/workflows/adr-check.yml`) is required before changing:
  - A top-level dependency
  - A naming convention
  - Error / logging schemas
  - A top-level directory

## Code Style & Testing

- `ruff` is the sole formatter and linter (`make fmt`).
- Keep full `mypy` strictness in strict packages (`domain`, `config`, `db`, `observability`, `auth`, `entities`, `universe`) and tighten relaxed packages as they are repaired.
- Place tests inside each workspace member's `tests/` directory.
- Do not add stub tools (`INV-9`), fallback weights for infeasible `cvxpy` solves (`INV-5`), or unverified benchmark numbers in docs (`INV-9`).

## Commits

- Conventional Commits: `feat`, `fix`, `chore`, `refactor`, `docs`, `test`, `ci`, `infra`.
- Subject line under 70 characters; explain intent in the body.
- Run Alembic migrations from `libs/db/`, never from the repo root.

## Setup

See [README.md](README.md) and [docs/onboarding-guide.md](docs/onboarding-guide.md).
