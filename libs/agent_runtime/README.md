# Astraeus Agent Runtime (`libs/agent_runtime`)

> **Status (`main`):** Legacy custom orchestrator with known defects (ephemeral in-memory runs, stub tools, broken cost tracking). **Target (`Planned — M4`, [ADR-0003](../../docs/adr/0003-full-suite-quant-rag-langgraph-gpu.md)):** Rebuild cleanly on **LangGraph** + **`PostgresSaver`**.

## North Star (`INV-1`, `INV-8`, `INV-9`)

- Strictly analysis-only — **zero** order submission, broker credentials, OMS, or buy/sell recommendation tools.
- **Zero stub tools (`INV-9`):** every registered tool invokes real deterministic quant (`libs/portfolio`, `libs/strategy`, `libs/regime`) or PIT hybrid RAG (`libs/rag`) logic with tests.
- **Zero LLM-fabricated math (`INV-8`):** every numeric figure cites a persisted deterministic tool-call ID; every text claim cites a retrieved `chunk_id` span. Missing evidence or infeasible `cvxpy` solves produce explicit `refused` outputs.

## Target LangGraph Topology (`AD-8`)

```mermaid
flowchart TD
    Q["Research Query + as_of + Holdings ID"] --> P["Planner Node"]
    P --> QT["Quant Tool Node\n(portfolio, stress, VaR, backtest, regime)"]
    P --> RT["RAG Evidence Tool Node\n(BM25 + pgvector HNSW + RRF + rerank)"]
    QT -->|"persisted run_ids"| SYN["Synthesizer Node (LLMProvider)"]
    RT -->|"<untrusted_data> XML chunks"| SYN
    SYN --> VER{"Verifier Node (INV-8)"}
    VER -->|"pass"| DONE["completed"]
    VER -->|"uncited claim, retries left"| SYN
    VER -->|"no evidence / infeasible / cap hit"| REF["refused / budget_exceeded"]
```

- **State & Checkpointing:** `langgraph-checkpoint-postgres` (`PostgresSaver`) stores every node edge in PostgreSQL (`thread_id` linked to `agent_runs`) — no Redis required, survives restarts, replayable in the UI.
- **Provider Abstraction (`LLMProvider`):**
  - `ollama` — optional local 3B–4B `Q4_K_M` model on RTX 4050 (6 GB VRAM, `--profile local-llm`)
  - `openai` / `anthropic` — optional cloud API keys
  - `replay` — deterministic fixture provider for GPU-free CI & `READ_ONLY_DEMO`
- **Analytical HITL:** Optional LangGraph interrupt/resume for approving a research brief or constraint-relaxation proposal — never trade execution.
- **Guardrails:** `<untrusted_data>` XML sandboxing, strict Pydantic tool-arg schemas, persisted per-node step/token/USD budget enforcement, and adversarial prompt-injection tests.

See [docs/architecture-overview.md](../../docs/architecture-overview.md), [docs/data-flow.md](../../docs/data-flow.md), and [docs/api-reference.md](../../docs/api-reference.md).
