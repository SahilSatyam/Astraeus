## Summary

<!-- 1–3 bullets on what changed and why. Link to ADR or milestone (`M0`–`M5`) when relevant. -->

## Invariant Checklist

- [ ] Strictly analysis-only (`INV-1`) — no trading/broker/OMS/`recommender` code.
- [ ] PIT `event_ts` + `knowledge_ts` respected (`INV-2`); raw `cvxpy` solver status surfaced (`INV-5`).
- [ ] No LLM-fabricated math (`INV-8`), no stub tools or unverified benchmarks (`INV-9`).
- [ ] ADR added under `docs/adr/NNNN-*.md` if changing top-level deps, naming, error/log schema, or dirs.

## Test Plan

- [ ] Unit/integration tests added or updated.
- [ ] `uv run ruff check . && uv run ruff format --check .` passes.
- [ ] `uv run mypy apps libs` passes.
- [ ] `uv run python scripts/import_audit.py && uv run python scripts/env-lint.py` passes.
- [ ] `uv run pytest` passes (full suite — not just `make test`).
- [ ] If `apps/web/` changed: `npm test && npm run lint && ./node_modules/.bin/tsc --noEmit --incremental false && npm run build` passes.

## Notes for Reviewers

<!-- Tradeoffs, follow-ups, gotchas. -->
