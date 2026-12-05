# Astraeus

## Venture
- **What it is:** An AI-powered quantitative market research, backtesting, portfolio analytics, and signal/recommendation analysis platform (analysis-only; no order execution or trading).
- **Who it serves:** Currently a solo operator / portfolio project (no external users or SLA commitments; open question whether the streamlined analysis-only direction stays personal/portfolio or targets external analysts/traders).

## Stage
- **Product / repo state (2026-12-05):** Pre-user codebase streamlined to 3 apps (`api`, `workers`, `web`) and 19 libraries in `libs/` (market data, PIT feature store, strategy backtester, portfolio & risk analytics, alt-data/NLP, RAG, agent runtime, recommender). Execution apps/libs, trading UI routes, and K8s/Terraform scaffolding have been removed. Production deployment is planned on a single VPS (`README.md`).

## Metrics
- **External users:** 0 (checked 2026-12-05)
- **Paying customers:** 0 (open / none reported, 2026-12-05)
- **Live deployment:** Not yet deployed to production (`README.md`, 2026-12-05)

## Runway
- **Infra budget:** `docs/infrastructure-evaluation.md` estimates ~$30–87/mo on a single Hetzner VPS (plus optional data/LLM APIs). Exact current monthly spend: open question.
- **Funding / revenue:** Bootstrapped / self-funded personal project; no fundraising ask.

## The ask
- None (no fundraising or customer ask active as of 2026-12-05).

## Documents
- [decisions/2026-12-05-analysis-only-scope.md](decisions/2026-12-05-analysis-only-scope.md) — Analysis-only scope decision (`Review: 2027-03-05 · open`)

## History
- **2026-12-05:** Founder dropped all actual trading / order execution from Astraeus scope — narrowed strictly to an analysis project; removed execution code/UI/K8s scaffolding, removed the prior phase implementation plan, and updated all documentation across `README.md`, `apps/web/README.md`, `CHANGELOG.md`, `CONTRIBUTING.md`, `SECURITY.md`, and `docs/*.md`.
