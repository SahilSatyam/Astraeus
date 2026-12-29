# Decision: Narrow Astraeus to a Local-First Interactive `cvxpy` Constraint & Portfolio Stress-Test Studio

> **Status: Superseded (2026-12-29)** by [`2026-12-29-resume-flagship-architecture.md`](2026-12-29-resume-flagship-architecture.md) and [`docs/adr/0003-full-suite-quant-rag-langgraph-gpu.md`](../../docs/adr/0003-full-suite-quant-rag-langgraph-gpu.md). Kept for decision history. The 2026-12-05 analysis-only boundary remains in force.

**Question:** After the 2026-12-05 decision to make Astraeus strictly analysis-only, which product direction should v1 pursue?

**Options considered:**

1. Continue as a general-purpose self-hosted quantitative research, backtesting, and AI research workbench.
2. Focus on private, local-first portfolio import, interactive `cvxpy` constraint diagnostics, and stress testing, with a public read-only demo.
3. Turn Astraeus into a multi-tenant hosted portfolio-analytics SaaS.
4. Reduce Astraeus to a standalone Python portfolio library without a web interface.

**Choice and why:** **Option 2.** Competitive research found that a general self-hosted FastAPI + Next.js workbench is a weak product niche: code-first quants prefer notebooks, marimo, and DuckDB/Parquet, while click-first allocators use free browser tools. The surviving gap is private local portfolio data combined with interactive `cvxpy` constraints, solver diagnostics, stress overlays, and risk attribution. Option 3 conflicts with the solo, self-hosted scope. Option 4 remains a possible future packaging route (`OQ-3`), not the v1 product. The read-only demo tests whether the studio is understandable and useful before more features are built.

The 2026-12-05 boundary remains unchanged: no live or paper order execution, broker integrations, OMS, kill-switches, or reconciliation loops (`INV-1`).

**Expected outcome:** A single-operator workbench that imports private CSV/JSON holdings, runs `MVO`, `Black-Litterman`, `CVaR`, `HRP`, and `ERC` through `cvxpy`, surfaces raw solver status without fabricated fallback weights (`INV-5`), applies historical crisis scenarios, and exports reproducible tearsheets. v1 is sequenced `E01` → `E02` → `E03` → `E05`, with `E05` `READ_ONLY_DEMO` ahead of `E04`. Multi-agent orchestration, core NLP/RAG, Redis, MinIO, vector search, and streaming leave the core scope. `E04` backtesting/regime analysis, optional single-call research briefs, and streaming are deferred post-v1.

The proposed OKR bands (cold start within five minutes, 50-asset solve plus render within five seconds, core API image at most 800 MB) are engineering targets, not measured results or confirmed business commitments.

**Kill criteria:** Revisit this direction after `E03` and the `READ_ONLY_DEMO` are live if target analysts cannot complete the import-to-diagnosis workflow, do not return to the tool, or if the operational cost clearly outweighs the personal or showcase value. Also revisit if the founder explicitly changes the product direction. If local-stack friction is the only blocker, prefer testing standalone Python/`uv` or `marimo` packaging (`OQ-3`) over re-expanding the platform.

Review: 2027-03-05 · changed (superseded by 2026-12-29-resume-flagship-architecture.md)
