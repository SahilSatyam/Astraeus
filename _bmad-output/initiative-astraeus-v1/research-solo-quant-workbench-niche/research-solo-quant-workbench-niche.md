---
title: 'competitive research: solo-quant-workbench-niche'
type: 'competitive'
topic: 'solo-quant-workbench-niche'
decision: 'Validate whether a self-hosted FastAPI + Next.js + cvxpy analysis-only workbench has a real, defensible niche against solo-quant OSS tools.'
source: 'bmad-deep-recon (run)'
status: complete
preset: 'standard'
validation: 'normal'
red_team: 'on'
claims_verified: 13
claims_unverified: 2
claims_disputed: 0
claims_overturned: 0
created: '2026-12-05'
updated: '2026-12-05'
---

# Competitive & Market Validation: Solo-Quant Self-Hosted Workbench

**Decision this research serves:** Validate whether a self-hosted `FastAPI + Next.js + cvxpy` analysis-only workbench has a real, defensible niche against solo-quant open-source tools (`OpenBB`, `QuantConnect Lean`, `VectorBT`, `Riskfolio-Lib`, `QuantStats`, `Zipline`), and identify the sharpest wedge—or falsify the thesis.

---

## 1. Executive Summary

**Verdict: Do NOT bet on a general-purpose `FastAPI + Next.js + cvxpy` workbench as an organic solo-quant product.** The broad "self-hosted quant research GUI" thesis is **falsified** for everyday solo quants, though a **narrow wedge** survives if positioned around **private local-first portfolio risk, factor attribution, and `cvxpy` stress-testing** (plus engineering showcase utility) rather than competing for daily backtest iteration.

Three verified findings drive this conclusion:
1. **Competitors leave a real functional gap—especially after OpenBB's August 2026 wind-down—but users do not want a heavy stack to fill it.** OpenBB Inc. wound down commercial operations on August 25, 2026 (handing ODP/Copilot to non-profit OpenBQ and Workspace to FINOS under Apache 2.0) and has **no native backtesting or `cvxpy` portfolio optimization** [2][3][35]. `Riskfolio-Lib` (`v7.4.1`) offers deep `cvxpy` optimization and Brinson attribution but has **no persistent database, no backtester, and no web UI** [12][13]. `QuantStats` (`v0.0.86`) is **static HTML only** and fractured across community forks [15][16]. `VectorBT PRO` paywalls advanced simulation ($25/mo) with no standalone web app [10], while `QuantConnect LEAN` gates its CLI behind a $10/mo seat and lacks a local browser UI [7].
2. **Solo quants actively reject multi-container web workbenches for alpha research.** When `Portfolio Visualizer` paywalled users ($30–$55/mo), retail/solo researchers migrated overwhelmingly to **free browser tools** (especially `Testfol.io`) or spreadsheets—not self-hosted Docker+DB apps [19][20][36]. Meanwhile, code-first quants prefer **Jupyter / `# %%` scripts + `DuckDB`/`Parquet`** over `TimescaleDB + FastAPI + Next.js` because web dashboards create rigidity (every new factor forces backend/UI wiring) and `TimescaleDB` operational overhead is unwarranted without high-concurrency live ingestion [21][22][31]. Even an existing FastAPI+React wrapper for NautilusTrader (`Nautilus-Web-Interface`) sits at just **70 GitHub stars and 22 forks** [23].
3. **Every layer of the proposed stack faces lighter substitutes.** `FINOS/OpenBB Workspace` already mounts FastAPI backends via `widgets.json` [4], `marimo` + `cvxportfolio` builds reactive Python/`cvxpy` portfolio web apps with zero TypeScript [24][25], and `Freqtrade` (~57.6k stars vs. `FreqUI` ~1.1k stars) proves self-hosted finance UIs gain mass adoption mainly as control planes for **live 24/7 bots** or **private net-worth ledgers** (`Ghostfolio`), neither of which an analysis-only workbench provides [26][27].

**Biggest caveat:** Several competitor data points (exact release date of `quantstats 0.0.86`, post-2025 commits on OSS `vectorbt`, `zipline-reloaded` `Optimize` API status, and star counts for `OpenAlgo`/`QuanTable`) could not be retrieved within the search budget and remain open questions.

---

## 2. Dimension 1: Competitor Teardown

| Competitor | Current Status (2025–2026) | Architecture & UI | Backtest / `cvxpy` / Risk Scope | License & Pricing | Key Solo-Quant Friction |
|---|---|---|---|---|---|
| **OpenBB (ODP / FINOS Workspace)** | **Commercial entity wound down Aug 25, 2026**; ODP/Copilot moved to non-profit OpenBQ; Workspace moved to FINOS [2][3] | Python (`openbb-core` FastAPI) + React Workspace (`widgets.json`) + MCP + Excel [1][4] | Unified market data + AI Copilot/MCP only; **no native backtester or `cvxpy`** [1][35] | Apache 2.0 (V5 & FINOS Workspace); formerly paid Lite (~$2,400/yr) [3][34][35] | Self-hosting build errors, Safari/Brave localhost SSL/CORS blocks, Conda extension conflicts [5] |
| **QuantConnect LEAN** | Active rolling master builds; NuGet `2.5.x+` [6] | C# (.NET) core + Pythonnet; VS Code extension + `lean ui` TUI; **no local browser web UI** [6][7] | Multi-asset event-driven backtester + **native `cvxpy`** (ECOS/SCS) + live trading [6][7] | Engine: Apache 2.0; **LEAN CLI gated behind $10/mo ($100/yr) Researcher Seat** [6][7] | Local Docker weight; strict `data/custom/...` CSV layout silently yields 0 trades [8] |
| **VectorBT (OSS & PRO)** | OSS `v0.28.2` (Dec 2025) [9]; 2026 OSS commits unverified; PRO commercial | NumPy/Numba Python library + Plotly/Jupyter HTML; **no standalone Web UI** [10] | Fast vectorized parameter sweeps; limit/stop orders, WFO & DuckDB/ArcticDB in PRO [10] | OSS: **Apache 2.0 + Commons Clause**; PRO: **$25/mo, $225/yr, $500 lifetime** [9][10] | Steep array-thinking curve; awkward path-dependent stops; PRO paywall [11] |
| **Riskfolio-Lib** | Very active: `v7.4.1` (Nov 4, 2026) [12] | Python library (`cvxpy` + `pandas`); Jupyter/Excel reports; **no Web UI, no DB** [12][13] | Deep convex opt (MVO, CVaR/EVaR, HRP, BL, Entropy Pooling, Brinson v7.0); **no backtester** [12][13] | **BSD 3-Clause** (free commercial use); optional commercial solvers (MOSEK/GUROBI) [12] | `SolverError: Solver 'ECOS' failed` on cardinality/non-linear models; solver tuning [14] |
| **QuantStats** | Upstream `v0.0.86` stagnant; active forks (`-reloaded`, `-lumi`, `-pro`) [15][16] | Python library (`stats`, `plots`, `reports`); **static HTML tearsheet only** [15] | 50+ single-benchmark metrics; **no multi-factor OLS/Brinson attribution** [15] | **Apache 2.0** [15] | Pandas/Python 3.12+ breakage upstream [16]; fragile `yfinance` deps; layout overlaps [33] |
| **Zipline-Reloaded** | Community maintained `v3.x` (`v3.0.5`, `v3.1.x`/`3.2.x`) [17] | Pure Python library + Pipeline API; **no Web UI** [17] | Event-driven equities/futures backtester; look-ahead-safe Pipeline [17] | **Apache 2.0** [17] | Quandl WIKI dead (BYO `csvdir`/Parquet); `conda`/`mamba` dependency friction; slow loops [17][18] |

### Key Takeaways from the Landscape
- **No tool combines all four pillars locally in one web app:** OpenBB owns data/widgets but punts quant math [1][4][35]; `Riskfolio-Lib` owns `cvxpy` optimization/Brinson but has no data store, backtester, or UI [12][13]; `QuantStats` is post-hoc static HTML [15]; `VectorBT` and `Zipline` are Python libraries without persistent GUIs [10][17]; `LEAN` is the closest unified engine with `cvxpy`, yet gates its CLI behind a paid seat and outputs local JSON without a local web UI [7][8].
- **Licensing trap on VectorBT:** VectorBT OSS is **Apache 2.0 with Commons Clause** [9]—not permissive Apache 2.0—meaning any third-party hosted/commercial workbench wrapping it faces license restrictions, whereas `Riskfolio-Lib` (BSD-3-Clause) [12] and `cvxportfolio` (Apache-2.0) [25] are permissively licensed.

---

## 3. Dimension 2: Solo-Quant Workflow & User Voice

1. **Notebooks/IDEs own exploration; web UIs are mostly for monitoring or non-coders.** Solo quants iterate in Jupyter or `# %%` interactive Python scripts (to avoid `.ipynb` out-of-order mutable state bugs), while web UIs (Streamlit, Dash, Panel/Voila, Grafana, React) are used primarily for live monitoring or sharing outputs [21][31]. Testing a new signal or factor in a web dashboard imposes rigidity when it requires backend rewrites and redeploys [21].
2. **Embedded `DuckDB + Parquet` is displacing `TimescaleDB` for solo research.** Quants explicitly avoid server-based `TimescaleDB/PostgreSQL` for research backtesting because server tuning, RAM/IOPS, and connection management add operational drag compared to zero-config in-process `DuckDB + Parquet` [22]. `TimescaleDB` is justified primarily for high-concurrency live WebSocket ingestion and multi-client ACID state [22].
3. **Portfolio Visualizer backlash validates *GUI demand*, NOT *heavy self-hosted stack demand*.** When Portfolio Visualizer capped its free tier (~15 assets, 10–15 year lookback cap) and priced Basic/Pro at ~$30–$55/month (~$360–$660/year), Reddit investors (`r/Bogleheads`, `r/investing`, `r/dividends`, `r/PersonalFinanceCanada`) revolted—and migrated mostly to **free browser tools** (`Testfol.io`, `Portfolio Lab`, `Portfolio Charts`) or Google Sheets/Excel [19][36]. `Testfol.io` now covers extended simulated tickers (`SPYSIM`, `QQQSIM`, `TLTSIM`), rebalancing bands, Monte Carlo, factor/tax reports, and an integrated Backtest Optimizer [20].
4. **Acute technical pains that *do* exist in the Python stack:**
   - **Data & leakage illusions:** Fragile `yfinance` setups, silent `NaN` Pipeline errors in Zipline [18], look-ahead bias, and "bar-close" fill illusions in notebooks [32].
   - **`cvxpy` solver fragility:** Users running `Riskfolio-Lib` / `cvxpy` repeatedly hit `SolverError: Solver 'ECOS' failed` or slow SCS/CLARABEL convergence when adding cardinality or complex risk constraints [14].
   - **Glue friction:** Chaining `VectorBT` + `Riskfolio-Lib` + `QuantStats` creates index/timezone/frequency handoff friction and Matplotlib `savefig` layout overlap bugs [33].

---

## 4. Dimension 3: White-Space & Defensibility Test

Why has no `FastAPI + Next.js + cvxpy` analysis workbench captured meaningful open-source adoption?
- **Low traction of standalone quant web GUIs:** `Black101081/Nautilus-Web-Interface` (a FastAPI + React/TypeScript/Tailwind admin and trading dashboard for NautilusTrader) sits at just **70 GitHub stars and 22 forks** [23]. Lightweight Streamlit alternatives like `engineerinvestor/Portfolio-Analysis` exist for visual factor/frontier demos [29], while `marimo` (`portfolio.py`) already delivers reactive Python + `mo.ui.data_editor` + Altair charts + WebAssembly HTML export without a JavaScript frontend [24].
- **The `OpenBB / FINOS Workspace` precedent:** OpenBB already provides a FastAPI-to-React widget protocol (`widgets.json` / `openbb-platform-api`) [4]. Even with >72,000 GitHub stars, OpenBB Inc. wound down commercially in August 2026 because of the **"Interface vs. Data" dilemma**: users happily take free OSS data plumbing, but refuse to pay for an interface layer without bundled proprietary data [2][28].
- **The `cvxportfolio` overlap:** Boyd and BlackRock contributors' `cvxportfolio` (`cvxgrp/cvxportfolio`) already combines `cvxpy` single/multi-period optimization with a transaction-cost-aware `MarketSimulator` in pure Python [25].

---

## 5. Cross-Dimension Insights

1. **The "Analysis-Only Trap":** Across open-source finance UIs, high-star adoption correlates with one of two recurring daily utilities: (a) **24/7 live bot execution & broker bridging** (`Freqtrade` ~57.6k stars with `FreqUI` ~1.1k stars [27]; `OpenAlgo` [38]), or (b) **private persistent net-worth/transaction accounting** (`Ghostfolio`, Docker + Postgres) [26]. Stripping live execution (`analysis-only`) while keeping a multi-service Docker/Postgres/Next.js stack removes the #1 driver of self-hosted UI retention while retaining maximum setup friction.
2. **Solo-Quant Split Brain (Code vs. Click):** Code-capable quants want `pip install` + `DuckDB/Parquet` + `# %%` scripts [22][31], whereas click-first asset allocators want zero-install browser tools (`Testfol.io`) [19][20]. A `docker compose up` `FastAPI + Next.js` app sits in an awkward valley between those two personas unless it makes *uploading private holdings/data* or *debugging `cvxpy` constraints visually* clearly faster than `marimo` or notebooks.

---

## 6. Contrary Evidence (Red-Team Bear-Case Pass)

### Strongest Bear Case Against a `FastAPI + Next.js + cvxpy` Workbench
Building and maintaining a bespoke FastAPI + Next.js workbench around `cvxpy` incurs a **high engineering surface** (dual Python/TypeScript codebases, auth/CORS, state sync, chart serialization, and quant dependency/API rot—as seen in dead/inactive frameworks like Enigma Catalyst and Blankly [37]) for a **weak competitive moat**:
- `cvxportfolio` [25] and `Riskfolio-Lib` [12] already solve the `cvxpy` math and simulation in Python;
- `marimo` already turns Python + `cvxpy` into a reactive web UI (`marimo run`) with zero Next.js code [24];
- `FINOS/OpenBB Workspace` already renders custom FastAPI routes via `widgets.json` [3][4];
- `Testfol.io` already handles interactive portfolio backtesting and optimization in the browser for free [20].

### Narrowest Surviving Counter-Case (What Would Have to Be True)
A self-hosted `FastAPI + Next.js + cvxpy` workbench has a defensible niche **only** at the intersection of three constraints:
1. **Strict local privacy / BYO data:** Proprietary return streams, internal factor matrices, or private multi-account CSV holdings that users will not paste into public cloud sites like `Testfol.io` [20].
2. **Interactive `cvxpy` constraint & attribution workbench:** Real-time visual stress-testing—adjusting turnover caps, Black-Litterman views, CVaR tails, and multi-factor/Brinson attribution side-by-side with solver diagnostics (handling `ECOS`/Clarabel failures gracefully [14]), which `Testfol.io` cannot express and `QuantStats` lacks [15][20].
3. **Engineering showcase value ("Hero Resume Project"):** Even where solo researchers prefer notebooks, a clean, single-command (`docker compose up`) FastAPI + Next.js + `cvxpy` terminal with a hosted read-only demo demonstrates production full-stack engineering that a `marimo` script or Jupyter notebook does not.

---

## 7. Recommendations (Bound to Downstream Decisions)

*(Confidence basis is stated per recommendation; feeds John [`/bmad-agent-pm`] on v1 scope/prioritization and Sally [`/bmad-agent-ux-designer`] on first-run UX.)*

1. **Position Astraeus explicitly as a "Local-First Portfolio Risk, Attribution & `cvxpy` Stress-Test Studio"—NOT a general backtesting IDE or OpenBB clone.** *(Confidence: High — grounded in Competitor Matrix [1][10][12][13][15][35] + User Voice [19][21]. Feeds John's PRD positioning.)*
   - *Why:* Competing with `VectorBT`/`LEAN`/`Zipline` on strategy iteration or `OpenBB` on data connectors is a losing battle against code-first Python + `DuckDB` [21][22]. None of `Riskfolio-Lib`, `QuantStats`, or `Testfol.io` combines **private CSV/holdings import + `cvxpy` optimization + multi-factor/Brinson attribution + solver diagnostics** in a unified interactive UI [13][15][20].
2. **Decide early between "Solo-Quant Adoption" and "Hero Resume Showcase" (do not accidentally optimize for neither).** *(Confidence: High — grounded in Red-Team evidence [24][26][27]. Feeds John's v1 scope.)*
   - If **Real Solo-Quant Adoption** is priority #1: expose the quant/portfolio core as a clean installable Python package (`pip`/`uv`) working on `Parquet`/`DuckDB` or `marimo`, or emit `FINOS Workspace` `widgets.json` endpoints [4][22][24].
   - If **Hero Full-Stack Resume Project + Personal Workbench** is priority #1: keep `FastAPI + Next.js`, **strip everything that bloats `docker compose up`**, and ship a **public read-only live demo** alongside 1-command local CSV import so visitors experience the `cvxpy` + risk UI in 30 seconds without cloning.
3. **Cut or defer AI/NLP copilots from v1.** *(Confidence: High — grounded in OpenBB's commercial wind-down [2][28] and crowded AI workspace/agent tooling (`OpenBB/FINOS`, `QuanTable`) [3][30]. Feeds John's scope cut.)*
   - *Why:* AI financial research wrappers are crowded and failed to sustain commercial differentiation at OpenBB [2][28][30], whereas deterministic `cvxpy` optimization + factor/tail-risk attribution is the genuinely underserved engineering surface.
4. **Design the `< 5 min` First-Run Wedge around `CSV Holdings Import -> Instant Portfolio Diagnostic -> Interactive cvxpy Rebalance / Stress Lab`.** *(Confidence: Medium-High — grounded in Ghostfolio's private-ledger hook [26] + Portfolio Visualizer paywall frustration [19] + Riskfolio solver pain [14]. Feeds Sally's UX flow.)*
   - *Why:* Empty backtest shells fail to retain users; importing a user's own ticker list or CSV holdings immediately delivers private, non-cloud utility (unlike `Testfol.io`) without requiring any strategy code.

---

## 8. Open Questions

1. **Exact `quantstats` `0.0.86` release timestamp & `vectorbt` 2026 commit cadence:** Could not verify exact publication date of `quantstats 0.0.86` or whether `polakowo/vectorbt` received 2026 commits after `v0.28.2` (`2025-12-12`). *(Action: inspect PyPI JSON API / GitHub commits directly if exact maintenance timelines become decision-critical.)*
2. **Zipline-Reloaded `Optimize` API status & exact latest `v3.2.x` date:** Search surfaced `v3.x` compatibility notes without confirming whether Quantopian's `Optimize` module remains supported.
3. **Willingness-to-clone test for Astraeus:** No community poll proves solo quants will run `Docker + Postgres + Next.js` for an analysis-only portfolio studio. *(Action: ship a minimal 3-screen `Portfolio & Risk Studio` MVP + public read-only demo, and test real user friction on `r/algotrading` / `r/quant`.)*

---

## 9. Source Appendix

| ID | Claim / Finding Supported | Publisher | Pub Date | Accessed | Confidence |
|---|---|---|---|---|---|
| [1] | OpenBB Platform V4/V5 FastAPI stack (`openbb-core`), Workspace, MCP, and Excel Add-in | [OpenBB Docs](https://docs.openbb.co) | unknown | 2026-12-05 | high |
| [2] | OpenBB Inc. commercial wind-down (Aug 25, 2026) & OpenBQ / open-source transition | [Substack / GitHub](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHur12qMGQVPGI2ZY0HgGOIwaMKc9lk_e1YMvtVYAObu9zgc7qChqxaXVXesQ5ox0JKPU7lfyZeHs8-oIzKeg_7G3JWDrhcW7qTjMBRDwyDR3awRcIyL5qUqeD49wxsrzvtNj2LHq2dzozvsD2-jHQYg1Kl57Dikwmn) | 2026-08-25 | 2026-12-05 | high |
| [3] | OpenBB Workspace transition to FINOS Workspace under Apache 2.0 | [FINOS / GitHub](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQETMxYMIy1zNvQuPb9aoJXk969jXhbqwVD3fkf_1EqX_6aMORVCtCWw_3T8rsfIZTIrO_iT0c_tmk8t7VcVXPs3LyldHCy_b3PscM4TsNMkLaS2qCqYY1zFwokJ1B0BsxL1hcZqbws59d_2KswJDh1FaOh2mwxxNhrHStYxsvJQ) | 2026 | 2026-12-05 | high |
| [4] | OpenBB Workspace `widgets.json` & `openbb-platform-api` FastAPI backend integration | [OpenBB / PyPI](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHig2jtsKr5zr36yVrPNuxvFbMCntEIZrPs9l_BQhVYrngs_9t8kUII3hjX_6SuV_pVOmWMmV1pTvYHHN-nwbGfPfwkCRhBnNec-hh7_Dv4FwPrSdyza10iXtiA3_0ppkrfv7xOgCIh_Q2hktsF6ry5nsjq5yaCNg==) | unknown | 2026-12-05 | high |
| [5] | OpenBB Workspace self-hosting build, localhost SSL/CORS, and Conda conflicts | [GitHub Issues / OpenBB](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQG1HcdMZtZaKBbO2zmubzdiikkctNPl-vli3n6iaepV7en2NcGbfZ-i2V2BZHg6AbmPKzpgAPy0c61xFUxwXa_t9678n0dUbSHQlQCNwIh2tawmUEk1XlKeiYh1ARH4evxrjzUWtJpC56L0) | unknown | 2026-12-05 | high |
| [6] | QuantConnect LEAN C#/Pythonnet architecture, rolling releases, Apache 2.0 | [GitHub (QuantConnect/Lean)](https://github.com/QuantConnect/Lean) | unknown | 2026-12-05 | high |
| [7] | QuantConnect pricing ($10/mo single Researcher Seat; CLI gating; `cvxpy` in Docker; no local web UI) | [QuantConnect](https://www.quantconnect.com) | unknown | 2026-12-05 | high |
| [8] | QuantConnect LEAN local Docker weight & strict `data/custom/...` silent zero-trade pain | [Reddit / QuantConnect Docs](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQH71l1cXpcXFvZiEWwqj_Z6-JiXoaFjO5lt5lt7n11sSEMP6GlRyBOLx8ynTR5ljP1K3x2TBR531ysQ5525rXvis-2sErq6aC2Dn2EZmgV49fl57JzmZVb4pP2FYMjf60pTiAHayXTgLQpCwHzWSU-epda3mRmjvUVu03U8jJAqB4ULRfnnXRqOh54PRByi8MZDUBAF4qPu) | unknown | 2026-12-05 | high |
| [9] | VectorBT OSS v0.28.2 (2025-12-12) & Apache 2.0 with Commons Clause license | [GitHub (polakowo/vectorbt)](https://github.com/polakowo/vectorbt/releases) | 2025-12-12 | 2026-12-05 | high |
| [10] | VectorBT OSS vs VectorBT PRO ($25/mo, $225/yr, $500 lifetime) & no standalone Web UI | [VectorBT PRO](https://vectorbt.pro) | unknown | 2026-12-05 | high |
| [11] | VectorBT user complaints (array curve, path-dependent stops, PRO paywall) | [QuantBrainAI / StackOverflow](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQF_e_AMgnO1jHTQ-_TBS_il4OT3L0_FfaN-xcAzlcwlqkr4dhGuGkUJGexY4HxLchaNzqLvWMFWBnUIGGWl6ZFMyRpGKv7kKwVNQOyixCGjlr2nj6XqH_8Xb6t28EnJ9Uo5bddsLSe52Ilg5lQmMfwqiTUwUHaIucAKwQ==) | unknown | 2026-12-05 | medium |
| [12] | Riskfolio-Lib v7.4.1 (2026-11-04), BSD 3-Clause, `cvxpy`, v7.0–7.3 features | [GitHub (dcajasn/Riskfolio-Lib)](https://github.com/dcajasn/Riskfolio-Lib) | 2026-11-04 | 2026-12-05 | high |
| [13] | Riskfolio-Lib scope boundary (no persistent DB, no backtester, no built-in Web UI) | [Riskfolio-Lib Docs](https://riskfolio-lib.readthedocs.io/en/latest/) | unknown | 2026-12-05 | high |
| [14] | Riskfolio-Lib / `cvxpy` open-source solver failures (`ECOS`) & commercial solver reliance | [PortfolioOptimization.org / arXiv](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHHNLRkt46QIDm2gdvGut2Nuga0ZRIGCeFkurHcoiar2T5xjv7RMgf10k4_BzGbujNPkrk2uAxPeSRun9kzSXRSX8rfdo_JHAV_kWUBCvLT9GYwqAGz8wY=) | unknown | 2026-12-05 | high |
| [15] | QuantStats v0.0.86, Apache 2.0, static HTML tearsheets, single-benchmark only | [GitHub (ranaroussi/quantstats)](https://github.com/ranaroussi/quantstats) | unknown | 2026-12-05 | high |
| [16] | QuantStats upstream stagnation & community forks (`-reloaded`, `-lumi`, `-pro`) | [PyPI (quantstats-reloaded)](https://pypi.org/project/quantstats-reloaded/) | unknown | 2026-12-05 | high |
| [17] | Zipline-Reloaded v3.x, Apache 2.0, dependency friction, Quandl deprecation & `csvdir` | [PyPI (zipline-reloaded)](https://pypi.org/project/zipline-reloaded/#history) | unknown | 2026-12-05 | high |
| [18] | Zipline user pain (`set_max_leverage`, Pipeline silent NaNs, slow event loops) | [Reddit / GitHub](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGO6q7xaJvBD_qxI_g8RoK4sqIzIC70efuGgwdNYbAFpwQyu72E15Ggi05OaPWVMupcdC1uhzmwJEz6Xjey2NCn9zGY0K-PAHLupbBjtgWTJt5PN3vyuTA8qleyZ2QIYJaYuc_qUZe-koXZvj2xS1b7IPJJknlIipQkrjMgcZbB) | unknown | 2026-12-05 | high |
| [19] | Portfolio Visualizer backlash (10–15yr cap, $30–$55/mo) & Reddit migration to browser tools | [Reddit](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEtq4om7zgJCjCgLL2ip2jEfy1nN98DSp-5m0W4ebPjW1rD4MUVx32pq4TDW_Vfqj9JnHBlLVj8XTYirq9n7WBzKhRmwiAuFmG0O4Gcmu6StgNQbxf_RVuse6CbqxUOxbFTzQBvkA1aJsn9G8cdsFC8ZEE8FNUb5Lb9) | unknown | 2026-12-05 | high |
| [20] | Testfol.io browser portfolio backtester, simulated tickers, Monte Carlo & Backtest Optimizer | [Testfol.io](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQElgC9B4wI5X7Xv2aTmbY4jnkcBB65pdpVPdXY8MqtF6GyLF51APLPSCRJ-jE2SCx7adN-qSp0eSp2tOyf3U7lyZCp0EHeaAn0PeaeWcVvYEkxO3SkFR7nBFOX-yIXKfK8Gfr0=) | unknown | 2026-12-05 | high |
| [21] | Web dashboard rigidity and development overhead vs. Jupyter Notebooks | [Medium / StackOverflow / Domino](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQE6q7C5Xs3Qa-aO-O60UxxYImS57XpcKu5ILo3N3_4eQ8auY7ci46JzsMvpmy1-s6Rebdvo6qM64nAdzWixR1CPaYor_6ANp0UMzPP_0S7_6eZGE5cFMSRNuzehx8Q3oYpeBCDEapB59TV6TNc7vtihCuIQhM22veszroXnnfwgmAkWMK8HA2YM8d_N9etgY9cdquOolZtdaCOa-Sk=) | unknown | 2026-12-05 | medium |
| [22] | Embedded DuckDB + Parquet vs server-based TimescaleDB/Postgres for research | [InfluxData / DuckDB / Reddit](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQE_LImPukxREFl2LBN_PEQOMDagrL_wWBUoKsZ07gUpDYm3I-wr-qXa9K4F2EodjPtD5AfnHGFdtr_3WBT4LSxDJz5cUKYsGAEC7Pjh34y9LlKfSDnjeetM1hLzZg5ntCLbmYbtvjPMprgBNeukYKj_ZOY=) | unknown | 2026-12-05 | high |
| [23] | `Nautilus-Web-Interface` FastAPI + React dashboard (70 stars, 22 forks) | [GitHub (Nautilus-Web-Interface)](https://github.com/Black101081/Nautilus-Web-Interface) | unknown | 2026-12-05 | high |
| [24] | `marimo` reactive Portfolio Calculator (`portfolio.py`) with `mo.ui.data_editor` & Wasm | [GitHub (marimo-team)](https://github.com/marimo-team/gallery-examples/blob/main/notebooks/dashboard/portfolio.py) | unknown | 2026-12-05 | high |
| [25] | `cvxportfolio` (Boyd/BlackRock) CVXPY SPO/MPO & `MarketSimulator` backtesting | [GitHub (cvxgrp/cvxportfolio)](https://github.com/cvxgrp/cvxportfolio) | unknown | 2026-12-05 | high |
| [26] | `Ghostfolio` self-hosted Docker+PostgreSQL wealth & portfolio tracker drivers | [GitHub (ghostfolio/ghostfolio)](https://github.com/ghostfolio/ghostfolio) | unknown | 2026-12-05 | high |
| [27] | `Freqtrade` (~57.6k stars) vs `FreqUI` (~1.1k stars) control-plane adoption pattern | [GitHub](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFTGrrgz5WE3X7ifrrPb5A8InLUAbn77a8pjBs-UL-Pq6vOm0laLV2i1diitlpt1L_cAeZQ863O01XV5jazwA7CB7Dtyfz1aFVJ6L58A3XiwCC0Oo8zppeipO4n) | unknown | 2026-12-05 | high |
| [28] | OpenBB "Interface vs. Data" commercial failure thesis | [Substack / Rebellion Research](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHGsGJWHNdBzdBV8TSM7tlEcVbfEMDMvKpn84lf-K0dtpVDI57cR-mUAomXpaK0YFzbzDOm66uq35AoIllYGlTOf4LSZxfLiFAPa0IJz3hcCFhky0Dgqj9TJ4MxGyN4fvK9tNetDDiIhprVnWeSYuDqRgWp3ai7tjiO) | 2026-08 | 2026-12-05 | high |
| [29] | Lightweight Streamlit self-hosted Portfolio Visualizer alternative (`Portfolio-Analysis`) | [GitHub (Portfolio-Analysis)](https://github.com/engineerinvestor/Portfolio-Analysis) | unknown | 2026-12-05 | medium |
| [30] | `QuanTable` multi-agent LLM investment research terminal | [GitHub (KaiOnCode/QuanTable)](https://github.com/KaiOnCode/QuanTable) | unknown | 2026-12-05 | high |
| [31] | Solo quants using Jupyter / `# %%` scripts vs companion UIs to avoid `.ipynb` state bugs | [Reddit / GitHub](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFbFObJgikLMF9mCSrQ4IGbgrja1z1TGNyntrKqUAaCDo07GoeMHCEE_QIVLCQ7thS6ywYuZgImpMAJaHkNzm_AL7AU1p5YYWvcleIrOg0zjGYrHB9svNzPPxZV1M-9DjZULwkl_rR3rEb41nvSeqEnR5_OJvElrd1Ki0kwp4uBTa9T-XI6VQd6Sq86swLV) | unknown | 2026-12-05 | high |
| [32] | Jupyter backtest leakage, bar-close fill illusions, and fragile `yfinance` auth setups | [Reddit (r/algotrading)](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQHvQUXttIqQHTwNkyY7Bz5l28IcV84a1jnDYjuGJynYp_uBBu9iNdlEjujqCjURrudQ0xWvjCHNg0ioo7KTswpDOnvTyEbEkZn_fYZC3pk7funI6ciPdkQrsQs5TDnW_SF72t9tLMbmXQOsFLwNA09Ebaoiv8F-_apj-gGS67OyvJRdU9mjbJf7PTlO-q75ZZUnXDhl7okoYw==) | unknown | 2026-12-05 | high |
| [33] | QuantStats `yfinance` fragility, Matplotlib layout overlaps, and library-chaining friction | [StackOverflow / PyPI](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQFd57lTEi7rC0p4MJYbqVpvJShixliz868_padU-d4FRnuOGVIxGYL2XihOgBhZpVjeYOq3oVTI1D2h7-NyTMG2NjqfhmfO21q60P58Uob1rnNq2Nuzg1-Nl2LAnFy31Enop2Ze0a5KcwoDQXR2FfmTLIxEPYOJIiKX3RvfmlRrSPSFXIkd2zIIstE0iC_xFlYS) | unknown | 2026-12-05 | medium |
| [34] | OpenBB hybrid commercial pricing (Workspace Lite ~$2,400/yr) | [OpenBB](https://openbb.co) | unknown | 2026-12-05 | medium |
| [35] | OpenBB Platform V5 / Workspace lacking native backtesting or `cvxpy` (Apache 2.0) | OpenBB V5 / PyPI / Ecosystem Docs (Round 2: `dim1a-r2-1.md` #4–5) | 2026 | 2026-12-05 | high |
| [36] | Portfolio Visualizer freemium limits (15 assets) and Basic/Pro pricing (~$30–$55/mo, ~$660/yr) | [Portfolio Visualizer / DataSavvy](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQGovqA7O2wAdHpfe4EfuZCJFG_FIc2qVrHUEJsfmgWG8RR5i9dtxAOlJt2vvTbOd4XgAjY5Pj-J6bg1GB1SC4cL-_LOuzPjjriBKypFaoj6jSFnyTOPu2Cehm9DZ5H7WR8ef8Co9_D_s5MYX0PPg_ewbXPlPdM=) | unknown | 2026-12-05 | high |
| [37] | Dead/stalled quant frameworks (`Catalyst`, `Blankly`) via dependency & API rot | [AutoTradeLab / GitHub](https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQEzeLNUwuJd7z-r0hvHd-NsA7jWt-sl2lFuBsg8vzOjpQPuoK-X7Qv4w7WH_YMy0BoqXgYH439H-0wcaQIQi1Vu_Z65MMLywxsJqnzVR6rq6oLJOTt6yVez-1xIxLgvcMTWX7Zs21d6LfnnlrpzvSEOOzdsj0aVnlVXhHofC6W2vSZlc_p5aSIAA0APdT7heOEWit2GdN3N322Igt2a2M4QwQ==) | unknown | 2026-12-05 | medium |
| [38] | `OpenAlgo` self-hosted Flask+React live broker platform | [GitHub (marketcalls/openalgo)](https://github.com/marketcalls/openalgo) | unknown | 2026-12-05 | high |

---

## 10. Staleness Map

Freshness policy (`competitive`: pricing/features 3 mo, trajectory 6 mo, sentiment 12 mo; `market` / `user-voice`: 18 mo; reference date `2026-12-05`):

| Claim | Class | Pub Date | Window | Re-check By | Status (`2026-12-05`) |
|---|---|---|---|---|---|
| OpenBB commercial wind-down & OpenBQ / FINOS Workspace transition [2][3] | trajectory | 2026-08-25 | 6 mo | 2027-02-25 | Fresh |
| VectorBT OSS latest release `v0.28.2` [9] | feature / maintenance | 2025-12-12 | 3 mo | 2026-03-12 | **Stale** (re-check 2026 OSS commits) |
| Riskfolio-Lib `v7.4.1` capabilities [12] | feature | 2026-11-04 | 3 mo | 2027-02-04 | Fresh |
| VectorBT PRO ($25/$225/$500), QuantConnect ($10/mo), Portfolio Visualizer ($30–$55/mo) pricing [7][10][36] | pricing | unknown (accessed 2026-12-05) | 3 mo | 2027-03-05 (from access) | Undated; re-check quarterly |
| Solo-quant workflow, DuckDB vs TimescaleDB, `Nautilus-Web-Interface` traction [21][22][23][31] | user-voice / market | unknown (accessed 2026-12-05) | 12–18 mo | 2027-12-05 (from access) | Undated; fresh at access |

**Earliest re-check required:** `2026-03-12` (already past for `polakowo/vectorbt` post-`v0.28.2` release status), followed by `2027-02-04` (`Riskfolio-Lib`) and `2027-02-25` (`OpenBB/FINOS Workspace` post-wind-down trajectory).
