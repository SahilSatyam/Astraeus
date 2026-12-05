---
topic: solo-quant-workbench-niche
type: competitive
decision: Validate whether a self-hosted FastAPI + Next.js + cvxpy analysis-only workbench has a real, defensible niche against solo-quant OSS tools (OpenBB, QuantConnect Lean, VectorBT, Riskfolio-Lib, QuantStats, Zipline).
preset: standard
validation: normal
red_team: "on"
created: "2026-12-05T17:06"
---

- (decision) Approved plan gate: standard preset (3 breadth-first subagents, 8 sources/round, max 2 rounds), normal validation, red_team=on, 6 named competitors (OpenBB, QuantConnect Lean, VectorBT, Riskfolio-Lib, QuantStats, Zipline), output in _bmad-output/research-solo-quant-workbench-niche/.
- (source) Round 1 digests saved: digests/dim1a-r1-1.md (OpenBB, Lean, Zipline), digests/dim1b-r1-1.md (VectorBT, Riskfolio-Lib, QuantStats), digests/dim2-r1-1.md (Solo-quant user voice & alternative UIs).
- (claim) ref=[1] status=unverified class=trajectory pub=2026-08 — OpenBB Inc. wound down commercial operations on 2026-08-25 despite >72,000 GitHub stars and open-sourced OpenBB Workspace, Copilot, Excel Add-in, and Open Data Platform under non-profit/community stewardship (OpenBQ / FINOS Workspace).
- (claim) ref=[2] status=verified class=pricing pub=2026-12 — QuantConnect LEAN core is Apache-2.0, but LEAN CLI is gated behind QuantConnect's paid Quant Researcher tier ($10/seat/mo or $100/seat/yr; Free plan excludes CLI) and local Docker usage requires BYO data in strict directory layouts.
- (claim) ref=[3] status=verified class=maintenance pub=2025-12 — VectorBT OSS (polakowo/vectorbt) latest PyPI release is v0.28.2 (2025-12-12); advanced features (limit/stop orders, WFO, DuckDB/ArcticDB data pipelines, streaming) are paywalled in VectorBT PRO ($25/mo, $225/yr, or $500 lifetime individual non-commercial).
- (claim) ref=[4] status=verified class=maintenance pub=2026-11 — Riskfolio-Lib (dcajasn/Riskfolio-Lib) is actively maintained (v7.4.1 released 2026-11-04, BSD-3-Clause) and built on cvxpy/pandas, delivering Jupyter/Excel optimization workflows but users hit open-source solver failures (ECOS/SCS/CLARABEL) on non-linear/cardinality constraints.
- (claim) ref=[5] status=unverified class=trajectory pub=2026-12 — QuantStats (ranaroussi/quantstats v0.0.86, Apache-2.0) provides static HTML/Matplotlib tearsheets and sparked community forks (quantstats-pro, quantstats-reloaded, quantstats-lumi).
- (claim) ref=[6] status=verified class=maintenance pub=2026-12 — Quantopian archived original Zipline/Pyfolio in 2020; zipline-reloaded (Apache-2.0) maintains Python/Pandas compatibility with Pipeline API but suffers conda/mamba dependency friction, slow event loops, and rigid data bundle ingestion.
- (claim) ref=[7] status=unverified class=alternative pub=2026-12 — No dominant turn-key self-hosted open-source GUI + cvxpy portfolio/backtest workbench exists; users seeking a portfolio optimization GUI fall back to SaaS Portfolio Visualizer or DIY Streamlit/Shiny/FastAPI+React apps.
- (source) Round 2 digests saved: digests/dim1a-r2-1.md, digests/dim1b-r2-1.md, digests/dim2-r2-1.md.
- (claim) ref=[1] status=verified class=trajectory pub=2026-08 — OpenBB Inc. wound down commercial operations on 2026-08-25; OpenBQ (BrightQuery-backed non-profit) took stewardship of Open Data Platform/Copilot and FINOS (Linux Foundation) took OpenBB Workspace (FINOS Workspace) under Apache 2.0. OpenBB Platform V5 and Workspace have no native backtesting or cvxpy portfolio optimization.
- (claim) ref=[3] status=verified class=licensing pub=2025-12 — VectorBT OSS (polakowo/vectorbt, v0.28.2 on 2025-12-12) is licensed under Apache 2.0 with Commons Clause (not pure Apache 2.0), and neither OSS nor PRO ships a standalone self-hosted web workbench UI (Plotly/Jupyter/HTML only).
- (claim) ref=[5] status=verified class=trajectory pub=2026-12 — QuantStats lacks built-in multi-factor regression/Brinson attribution and interactive web dashboards (static HTML only); upstream stagnation and Python 3.12+/Pandas incompatibilities drove forks quantstats-lumi, quantstats-reloaded, and quantstats-pro.
- (claim) ref=[8] status=verified class=pricing pub=2026-12 — QuantConnect allows a single $10/mo (~$100/yr) Researcher Seat (2-seat minimum applies only to Team/Firm); LEAN bundles cvxpy (ECOS/SCS) in Docker, but has no standalone local web UI (VS Code Local Platform + lean ui TUI only).
- (claim) ref=[9] status=verified class=market pub=2026-12 — Portfolio Visualizer restricted free tier (~15 assets, 10–15yr lookback cap) and charges ~$30–$55/mo (~$360–$660/yr); Reddit backlash pushed users primarily to free browser tools (Testfol.io, Portfolio Lab, Portfolio Charts) or spreadsheets rather than heavy self-hosted multi-container stacks.
- (claim) ref=[10] status=verified class=alternative pub=2026-12 — Self-hosted OSS quant web GUIs have low traction (e.g., Nautilus-Web-Interface at 70 stars / 22 forks) and quants favor embedded DuckDB+Parquet over TimescaleDB/Postgres for research due to zero operational overhead.
- (source) Red-Team digest saved: digests/red-team-1.md.
- (claim) ref=[11] status=verified class=alternative pub=2026-12 — OpenBB/FINOS Workspace already mounts custom FastAPI backends via widgets.json / openbb-platform-api, and marimo + cvxportfolio already provides reactive Python/cvxpy portfolio web apps without a Next.js stack.
- (claim) ref=[12] status=verified class=alternative pub=2026-12 — Testfol.io already delivers free browser-based portfolio backtesting, simulated long histories (SPYSIM/QQQSIM/TLTSIM), rebalancing bands, Monte Carlo, and a Backtest Optimizer.
- (claim) ref=[13] status=verified class=market pub=2026-12 — Self-hosted finance UIs with high traction rely on either 24/7 live broker execution (Freqtrade ~57.6k stars vs FreqUI ~1.1k stars; OpenAlgo) or private persistent net-worth ledgers (Ghostfolio)—drivers an analysis-only cvxpy workbench lacks.
- (event) Synthesis initiated for research-solo-quant-workbench-niche.md.
- (claim) ref=[7] status=verified class=alternative pub=2026-12 — No dominant turn-key self-hosted OSS GUI + cvxpy portfolio/backtest workbench exists; existing OSS quant GUIs are live-trading focused (Nautilus-Web-Interface at 70 stars/22 forks, OpenAlgo) or lightweight Streamlit apps (Portfolio-Analysis).
- (claim) ref=[14] status=unverified class=maintenance pub=2025-12 — Whether polakowo/vectorbt OSS received commits or 1.x releases in 2026 after v0.28.2 (2025-12-12) remains unverified (one piwheels summary conflicts with GitHub search results).
- (claim) ref=[15] status=unverified class=maintenance pub=unknown — Exact release date of quantstats v0.0.86 and availability of Quantopian's Optimize API in zipline-reloaded remain unverified.
- (event) Semantic citation review flagged mismatches on [1], [3], [15]/[16], [19], [21], [23], uncited Catalyst/OpenAlgo/QuanTable refs, and frontmatter claim counts; report and ledger updated to resolve all findings.
