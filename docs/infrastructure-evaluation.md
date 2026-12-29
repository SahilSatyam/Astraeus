# Infrastructure & GPU Evaluation

Status tags are defined in [architecture-overview.md](architecture-overview.md). Sizes below reflect the **two-profile target** in [ADR-0003](adr/0003-full-suite-quant-rag-langgraph-gpu.md): a **local RTX 4050 (6 GB VRAM) dev workstation** and a **lean CPU-only VPS** for the public `READ_ONLY_DEMO`. Numbers marked "target/estimate" are budgets to measure during M0–M5, not benchmark results.

## 1. Local Workstation — RTX 4050 (6 GB VRAM)

| Component | Precision / Mode | Est. VRAM | Runs Where |
|---|---|---|---|
| `ProsusAI/finbert` (sentiment) | FP16 batch | ~0.45 GB | `gpu-worker` (`--profile gpu`) |
| `BAAI/bge-base-en-v1.5` (768-d embedder) | FP16 batch | ~0.25 GB | `gpu-worker` (`--profile gpu`) |
| `BAAI/bge-reranker-base` (cross-encoder) | FP16 batch (top-20 → top-5) | ~0.55 GB | `gpu-worker` (`--profile gpu`) |
| `en_core_web_sm` (spaCy NER) | CPU | 0 GB | `gpu-worker` CPU |
| PyTorch activations + CUDA context | Tuned `batch_size` | ~0.8–1.2 GB | Peak NLP ≈ **2.5–3.0 GB** |
| Optional local synthesis LLM (`3B–4B Q4_K_M`) | 4-bit quantized (Ollama) | ~2.2–3.0 GB | `ollama` (`--profile local-llm`) |

### 6 GB VRAM Operational Rules

1. **Do not load 7B–8B local LLMs alongside NLP models** — guaranteed OOM on 6 GB VRAM.
2. **Sequential batching & cache release:** `gpu-worker` runs sentiment → embed → free CUDA cache (`torch.cuda.empty_cache()`) when idle so local 3B–4B synthesis retains headroom (keep total peak `<= 5.2 GB` to leave room for the OS display compositor).
3. **Zero-GPU fallback:** `api`, CI, and the hosted demo never import CUDA `torch` (`AD-9`).

## 2. Hosted Public `READ_ONLY_DEMO` (CPU-Only VPS)

Because the public demo serves **pre-seeded PostgreSQL artifacts** (`INV-7`) — market bars, tearsheets, backtest/regime runs, RAG traces with `chunk_id` citations, and replayable LangGraph transcripts — **no GPU and no paid LLM key are required in production.**

| Resource | Target Budget | Basis |
|---|---|---|
| vCPU | 2–4 | Light SQL + occasional `cvxpy` bursts |
| RAM | 4–8 GB | `postgres` (`timescaledb-ha:pg16`) + slim `api` + `web` + `caddy` |
| Disk | 30–50 GB SSD | Bars, EDGAR corpus/chunks, HNSW index, encrypted dumps |
| Monthly cost (estimate) | ~$30–$50 | Single VPS; verify provider pricing before committing |
| Core `api` image | `<= 800 MB` compressed | Requires CPU/GPU split in M0 (`AD-9`) |

## 3. Measurement Checklist (Before Locking Host Size)

1. Record slim Python `3.13` CPU-only `api` image size compressed (target `<= 800 MB`).
2. Benchmark RTX 4050 peak VRAM via `nvidia-smi` / `torch.cuda.max_memory_allocated()` across EDGAR ingest (FinBERT + BGE + reranker) and 3B–4B Ollama synthesis.
3. Time 50-asset, 5-year `cvxpy` solves (`CLARABEL` / `HIGHS` / `SCS`) and p95 latency / RSS.
4. Confirm `postgres` RSS with `timescaledb-ha:pg16` + `pgvector` HNSW index populated.

## 4. Simplifications Retained

| Decision | Benefit |
|---|---|
| Drop Redis, MinIO, Celery | Eliminates 3 extra containers; LangGraph uses `PostgresSaver` directly |
| Use `timescale/timescaledb-ha:pg16` | Native TimescaleDB + `pgvector` without custom Dockerfile compilation |
| Keep `api` CPU-only | Slim image, fast CI builds, zero GPU needed for public reviewer demo |
| Replay `LLMProvider` for CI & demo | Deterministic, zero-cost, flake-free automated testing & showcase hosting |
