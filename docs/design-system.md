# Design System (`apps/web`)

Three-layer token architecture (`primitive → semantic → component`) and state specifications for the Astraeus dark-first quantitative research terminal (`Next.js 16` + `Tailwind CSS 4` + `src/styles/tokens.css`).

> **Scope:** Design contract for `apps/web`. Never hardcode hex values inside components — reference semantic or component CSS variables (`var(--...)`) so themes and status semantics stay uniform across charts, grids, and agent trace views.

---

## 1. Three-Layer Token Architecture

```text
Primitive (raw palette & scale values)
       ↓
Semantic (meaning & theme aliases)
       ↓
Component (widget-specific tokens)
```

### Layer 1 — Primitives (`src/styles/tokens.css`)

```css
:root {
  /* Neutrals — dark terminal canvas */
  --slate-950: #090d14;
  --slate-900: #0f1623;
  --slate-850: #151e2e;
  --slate-800: #1e293b;
  --slate-700: #334155;
  --slate-400: #94a3b8;
  --slate-100: #f1f5f9;

  /* Status & Finance Accents */
  --emerald-500: #10b981;
  --amber-500:   #f59e0b;
  --rose-500:    #f43f5e;
  --sky-500:     #0ea5e9;
  --indigo-500:  #6366f1;

  /* Spacing & Radius */
  --space-1: 0.25rem;
  --space-2: 0.5rem;
  --space-3: 0.75rem;
  --space-4: 1rem;
  --radius-sm: 0.25rem;
  --radius-md: 0.375rem;
}
```

### Layer 2 — Semantic Aliases

```css
:root {
  --bg-canvas:        var(--slate-950);
  --bg-surface:       var(--slate-900);
  --bg-elevated:      var(--slate-850);
  --border-subtle:    var(--slate-800);
  --border-strong:    var(--slate-700);
  --text-primary:     var(--slate-100);
  --text-muted:       var(--slate-400);

  /* Domain & Invariant Semantics */
  --status-optimal:   var(--emerald-500);
  --status-warning:   var(--amber-500);
  --status-error:     var(--rose-500);
  --status-info:      var(--sky-500);
  --accent-agent:     var(--indigo-500);

  /* Financial Series */
  --pnl-positive:     var(--emerald-500);
  --pnl-negative:     var(--rose-500);
  --pnl-neutral:      var(--slate-400);
}
```

### Layer 3 — Component Tokens

```css
:root {
  --banner-radius:         var(--radius-md);
  --chip-bg:               var(--bg-elevated);
  --chip-border:           var(--border-strong);
  --grid-row-height:       28px;
  --grid-header-bg:        var(--bg-surface);
  --btn-disabled-bg:       var(--slate-800);
  --btn-disabled-fg:       var(--slate-400);
}
```

---

## 2. Typography & Information Density

| Role | Font Family | Size / Line-Height | Rule |
|---|---|---|---|
| UI prose & headings | Sans (`Inter` / system) | `13px / 1.4` base, compact headings | Dense terminal layout; avoid oversized hero padding inside app screens |
| Numeric tables, weights, VaR, Sharpe | Sans or Mono | `12–13px / 1.3` | **Mandatory `font-variant-numeric: tabular-nums`** for vertical alignment |
| Tickers, `chunk_id`, `run_id`, SHA-256 hashes, timestamps | Mono (`JetBrains Mono` / system) | `11–12px / 1.35` | Always display UTC ISO timestamps on PIT labels (`INV-2`) |

---

## 3. Core Component State Specifications

Every signature invariant (`INV-1`..`INV-9`) maps directly to an unambiguous visual state.

### `OptimizationStatusBanner` (`INV-5`)

Never render placeholder or fallback weights on non-`optimal` outcomes.

| State | Accent Token | Label | Required Content |
|---|---|---|---|
| `optimal` | `--status-optimal` | `OPTIMAL` | Solver name, solve duration (ms), active binding constraints |
| `infeasible` | `--status-error` | `INFEASIBLE` | Raw `cvxpy` status, conflicting constraint groups, **"No weights returned"** |
| `unbounded` | `--status-error` | `UNBOUNDED` | Raw status + prompt to add budget/`box` constraint |
| `solver_error` | `--status-warning` | `SOLVER ERROR` | Raw status / timeout message (`3 s` solver / `8 s` outer limit) |

### `AgentRunNode` / LangGraph Trace Step (`INV-8`)

| State | Accent Token | Border | Details Displayed |
|---|---|---|---|
| `running` | `--status-info` | pulsing subtle | Active node name, elapsed ms |
| `ok` | `--status-optimal` | `--border-subtle` | Tool name, persisted `run_id` / `chunk_id` count, tokens, USD |
| `tool_error` | `--status-warning` | `--status-warning` | RFC 7807 `code` + `trace_id` |
| `blocked_injection` | `--status-error` | `--status-error` | Triggered `<untrusted_data>` guardrail indicator |
| `refused` | `--status-warning` | dashed | Explicit reason (missing RAG evidence or infeasible quant tool) |
| `budget_exceeded` | `--status-error` | `--status-error` | Consumed vs capped steps/tokens/USD |

### `CitationChip` (`INV-2`, `INV-8`)

| Property | Default | Hover | Active (drawer open) | Missing / Unverified |
|---|---|---|---|---|
| Background | `--chip-bg` | `--bg-surface` | `--accent-agent` (15% alpha) | `--status-error` (15% alpha) |
| Border | `--chip-border` | `--accent-agent` | `--accent-agent` | `--status-error` |
| Text | `--text-primary` | `--text-primary` | `--text-primary` | `--status-error` |
| Tooltip / Drawer | `chunk_id` + accession | Quote span preview | Full chunk + `knowledge_ts` | Verifier rejection tag |

### `ReadOnlyDemoBadge` & Mutation Controls (`INV-7`)

- When `ASTRAEUS_READ_ONLY_DEMO=true`: display a persistent subtle header pill (`READ-ONLY DEMO`, `--status-info` border) explaining visitors can inspect persisted runs across all three pillars anonymously.
- Disabled mutating buttons use `--btn-disabled-bg` / `--btn-disabled-fg` with tooltip: *"Disabled in public read-only demo mode."*

### `DataFreshnessBadge` & Retrieval Mode (`INV-2`, `AD-9`)

| State | Accent Token | Meaning |
|---|---|---|
| `fresh` | `--status-optimal` | Zero open gaps for selected `as_of` |
| `gap_detected` | `--status-warning` | Missing sessions detected via `exchange_calendars` |
| `dlq_error` | `--status-error` | Failed ingestion records awaiting replay |
| `hybrid_reranked` | `--accent-agent` | BM25 + `pgvector` HNSW (`768-d`) + `bge-reranker-base` |
| `bm25_fallback` | `--status-warning` | `gpu-worker` offline; explicit FTS/BM25-only degradation |

---

## 4. Charting & Accessibility

- Use **Lightweight Charts v5** (`chart.addSeries(...)`) for OHLCV/time-series; **ECharts 6** for heatmaps, correlation matrices, attribution waterfalls, efficient frontiers, and HMM regime timelines.
- Minimum **4.5:1** text contrast on dark canvas (`--slate-950` / `--slate-900`).
- Never communicate positive/negative PnL or solver status by color alone — pair every status color with an explicit text label or icon (`OPTIMAL`, `INFEASIBLE`, `+/-` sign).
- Keyboard-first focus rings (`2px solid var(--status-info)`) across command palette (`cmdk`), virtualized grids, and citation chips.
