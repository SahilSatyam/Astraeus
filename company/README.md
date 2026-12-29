# Project Record

This folder holds the **project intent, scope boundaries, and product-level decisions** for Astraeus. Astraeus is an **open-source engineering showcase / resume flagship project**, not a fundraising startup — so investor data rooms, cap tables, and customer-pipeline tracking are intentionally omitted.

## Layout

- `company.md`: What Astraeus is, who evaluates it, current build stage, hardware/budget envelope, and key history.
- `founder.md`: Solo builder profile, showcase priorities, hardware constraints, and engineering values.
- `decisions/YYYY-MM-DD-<slug>.md`: Dated scope and product decisions (question, options, choice, expected outcome, review criteria).

## Relationship to `docs/adr/`

- `company/decisions/` captures **why** and **what** (scope, showcase goals, hardware constraints).
- `docs/adr/NNNN-*.md` captures **how** (architecture, top-level dependencies, runtime, data/security contracts) and is enforced by `.github/workflows/adr-check.yml`.
- When memory or older docs disagree with `company/decisions/` and `docs/adr/0003-full-suite-quant-rag-langgraph-gpu.md`, those accepted decision records win.
