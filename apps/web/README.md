# Astraeus Web — Research Terminal & BFF (`apps/web`)

Next.js 16 (App Router), React 19, TypeScript (`^5.9.3`, [ADR-0001](../../docs/adr/0001-web-tooling-and-jose-jwt.md)), and Tailwind CSS 4. Strictly analysis-only (`INV-1`).

## Architecture & Auth Rule (`AD-4`)

- Browser code fetches **exclusively** through `/api/proxy/*` — **never** directly to `http://localhost:8000` or under NextAuth's `/api/auth/*`.
- `/api/proxy/[...path]/route.ts` mints short-lived HS256 JWTs (`<= 300 s`) using `jose` (`^4.15.9`) and forwards to FastAPI.
- In `READ_ONLY_DEMO` mode, visitors browse pre-seeded persisted artifacts across all 3 showcase pillars via `GET`; mutations return `403`.

## Route Map

| Route | Status | Purpose |
|---|---|---|
| `/` | Live | Home |
| `/data-health` | Live | Market-data runs, gaps, lineage |
| `/login` | Live | Credentials sign-in (NextAuth 4) |
| `/api/auth/[...nextauth]` | Live | NextAuth handlers |
| `/api/health` | Live | Health check |
| `/api/proxy/[...path]` | Live | Signed HS256 BFF proxy |
| Portfolio / Constraint / Stress Studio | Planned (`M1`) | CSV import, `cvxpy` solves, infeasibility & dual diagnostics, tearsheets |
| Backtest & HMM Regime Lab | Planned (`M2`) | Cost-honest equity curves, walk-forward, PSR/DSR, HMM posteriors |
| Hybrid RAG Search & Eval Viewer | Planned (`M3`) | EDGAR search, `chunk_id` citations, Recall@k / MRR benchmarks |
| LangGraph Agent Trace Inspector | Planned (`M4`) | Replayable step graphs, tool calls, citations, cost/budget telemetry |

## Development

```bash
npm ci --legacy-peer-deps   # required for next-auth@4 peer range (.npmrc)
npm run dev
```

## Verification

```bash
npm test                                      # vitest (vite ^8)
npm run lint                                  # eslint
./node_modules/.bin/tsc --noEmit --incremental false
npm run build
npm run test:e2e                              # Playwright
```

## Notes

- `lightweight-charts` is `^5.3.0`: call `chart.addSeries(...)` (not removed v4 helpers).
- Follow three-layer tokens and component state specs in [`docs/design-system.md`](../../docs/design-system.md) (never hardcode hex values inside components).
- Regenerate API types when FastAPI runs: `npm run generate:api`.
- `(recommendations)/approve` and WebSocket streaming are `[Pruned / Removed]` per [ADR-0003](../../docs/adr/0003-full-suite-quant-rag-langgraph-gpu.md).
