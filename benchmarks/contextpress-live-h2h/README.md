# ContextPress Live Multi-Turn Head-to-Head Coding Benchmark (`v2.6.1`)

Reproducible **zero-API-charge live coding benchmark** (`python -I run_live_h2h_benchmark.py qwen2.5-coder:3b`) comparing three context-management policies on the **exact same local coding LLM** (`qwen2.5-coder:3b`, `Q4_K_M`, `temperature = 0.0`, `seed = 42`, `num_ctx = 8192`, **`OLLAMA_KV_CACHE_TYPE=f16`**) across **6 held-out multi-turn software engineering tasks × 7 live LLM turns per task = 42 live LLM calls per policy (126 live LLM requests total)** on an **NVIDIA GeForce RTX 3050 4 GB Laptop GPU** (CUDA).

Unlike synthetic byte-counting simulations (`benchmarks/contextpress-v261/`), every single turn in this benchmark sends a live request to `http://127.0.0.1:11434/api/chat` starting from a cold prefix (`prev_sent = []` on Turn 1), records **actual model BPE token counts (`prompt_eval_count`, `eval_count`)** and **real CUDA GPU prefill & wall-clock latency (`prompt_eval_duration`, wall-clock ms)**, and runs the model's generated Python code against an isolated **`python -I -m unittest` test suite** on every turn.

## Measured Results (`LIVE_H2H_RESULTS.json` — `sha256: e59fc1e9d6d31be6dda086ff4f57b5002156c2673a94712ae10d991eb78045e5`)

| Metric (`126` Live LLM Requests, `7` Turns × `6` Tasks) | `full_history` (Append-Only) | `tool_safe_sliding_window` (Rule-Based Pruning) | **`contextpress_hysteretic` (Hysteretic + Spec Pin)** |
| :--- | :---: | :---: | :---: |
| **Held-Out `unittest` Pass Rate** | `1 / 6` (`16.67%`, `T04`) | `1 / 6` (`16.67%`, `T04`) | **`1 / 6` (`16.67%`, `T04` — 0 regression)** |
| **Compaction Events (`42` turns/arm)** | `0` | `24` (`4.0 / task`) | **`14` (`2.3 / task`, `-41.7%` fewer resets)** |
| **Real BPE Prompt Tokens (`prompt_eval_count`)** | `192,079` | `118,467` (`-38.32%`) | **`100,156` (`-47.86%`)** |
| **Final-Turn Real BPE Prompt Tokens (Sum of 6)** | `44,991` (peak `8,126`) | `19,565` (`-56.51%`) | **`18,062` (`-59.85%`, peak `3,561`)** |
| **Real CUDA GPU Prefill Time (`prompt_eval_duration`)** | `94,622.3 ms` (`94.62s`) | `86,209.6 ms` (`86.21s`, `1.10×`) | **`45,035.4 ms` (`45.04s`, `2.10×` faster)** |
| **Modeled OpenAI `0.10x` KV-Cached Cost** | `64,290.7` | `96,566.4` (**`+50.20%` worse**) | **`58,305.1` (`-9.31%` vs Full · `-39.62%` vs Sliding)** |
| **Modeled Anthropic `1.25x` Write / `0.10x` Read Cost** | `76,813.7` | `120,099.5` (**`+56.35%` worse**) | **`71,718.8` (`-6.63%` vs Full · `-40.28%` vs Sliding)** |

## Three Key Empirical Findings

1. **`2.10×` Faster Real CUDA GPU Prefill (`45.04s` vs `94.62s`):** Even though `tool_safe_sliding_window` sent `-38.32%` fewer raw tokens than `full_history`, shifting message index 1 on `24/42` turns forced `llama.cpp` (`llama-server.exe`) to evict its GPU KV-cache slot (`86.21s` prefill — barely `1.10×` faster than `full_history`, and **slower** than `full_history` on `T02`, `T04`, and `T05`). By pinning Turn 1 (`cur[0..2]`) byte-identically and applying high/low-watermark hysteresis (`2,850 → 1,350` est tokens), `contextpress_hysteretic` cut real CUDA prefill time in half (**`45.04s`**, **`2.10×` speedup**).
2. **Even Over a Short 7-Turn Horizon, Sliding-Window Raises Modeled Cloud KV Cost by `+50.20%` (`+56.35%` at `1.25x` Write):** Under `0.10x` cached-prefix pricing, `contextpress_hysteretic` reduced modeled KV cost by **`-9.31%`** vs `full_history` and **`-39.62%`** vs `tool_safe_sliding_window` on 7-turn sessions (scaling up to **`-48.79%`** across 28-turn sessions in `benchmarks/contextpress-v261/`).
3. **Hardware Discovery — Avoid `OLLAMA_KV_CACHE_TYPE=q4_0` on 2-KV-Head GQA Coding Models (`qwen2.5-coder:3b`):** `qwen2.5-coder:3b` uses Grouped-Query Attention with `16` query heads sharing only `2` KV heads (`8:1` GQA ratio). Running Ollama with 4-bit KV quantization (`--cache-type-k q4_0 --cache-type-v q4_0`) induced severe token-duplication syntax errors (`OrderedDictDict`, unmatched brackets) even on `359`-token zero-noise prompts. Running **`OLLAMA_KV_CACHE_TYPE=f16`** + **`contextpress_hysteretic`** kept peak prompt length at `3,561` tokens (fitting comfortably inside a 4 GB RTX 3050 GPU, whereas `full_history` hit `8,126 / 8,192` tokens on Turn 7) with `100%` valid Python AST generation. Also note honestly: a standalone `3B` `Q4_K_M` model solved `1/6` (`16.67%`, `T04_gcra_dual_rate_limiter`) of these multi-constraint systems tasks across *all three* context policies—confirming zero quality regression from compaction while showing why `3B` models target scoped tasks rather than open-ended frontier parity.

## Reproduce Locally ($0 API Cost)

```bash
# Always run 2-KV-head 3B GQA coding models with f16 KV cache (fits 4 GB VRAM cleanly under ContextPress)
export OLLAMA_KV_CACHE_TYPE=f16
ollama pull qwen2.5-coder:3b
python -I benchmarks/contextpress-live-h2h/run_live_h2h_benchmark.py qwen2.5-coder:3b --fresh
```
