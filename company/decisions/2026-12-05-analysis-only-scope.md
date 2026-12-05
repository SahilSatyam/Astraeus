# Decision: Restrict Astraeus to Analysis Only (No Actual Trading)

**Question:** Should Astraeus perform live or paper trading (via OMS / Alpaca / IBKR) or operate strictly as a quantitative research and portfolio analysis project?

**Options considered:**
1. Career / portfolio quant-infra artifact with autonomous paper trading
2. Solo live trading bet (\$1–2k initial capital via LRS + IBKR)
3. Commercial wedge (unbundled OMS/risk sidecar for AI trading bots)
4. Analysis-only workbench (no live or paper order execution)

**Choice and why:** **Analysis-only (Option 4).** The founder decided on 2026-12-05 not to perform any actual trading from Astraeus and to keep it strictly as an analysis project. This eliminates LRS/IBKR compliance friction, 5-second broker reconciliation complexity, kill-switch/execution liability, and infrastructure drag against small capital.

**Expected outcome:** A simpler, single-VPS research stack focused on market data ingestion, PIT feature engineering, backtesting, portfolio/risk analytics, and AI/RAG research workflows, with all 19 repo documents aligned to this scope as of 2026-12-05.

**Kill criteria:** Revisit only if the founder explicitly decides to validate a live/paper strategy or spin out the deprecated OMS/risk layer (`apps/oms`, `libs/brokers`, `libs/trading`, `libs/risk`) into a separate project.

Review: 2027-03-05 · open
