# ContextPress Deterministic Prefix-Cache Stability & Compression-Ratio Simulation (`v2.6.1`)

- **License:** `MIT` (100% public, zero third-party dependencies)
- **One-Command Reproduction:** `python -I benchmark_contextpress.py`
- **Raw Synthetic Fixtures:** `fixtures/multiturn_swe_trajectories.json` (`SHA-256: 9cfdd1bb73c560fde77532e699576f4e578f9497b5fa4933109fb5a07922a403`)
- **Machine-Readable Output:** `BENCHMARK_RESULTS.json`
- **Workload:** `5` deterministic synthetic coding-agent trajectories × `28` simulated tool-calling turns = **`140` simulated requests** (`ceil(utf8_json_bytes / 4)` estimated tokens; `high_watermark = 12,000`, `low_watermark = 7,200`, `keep_recent = 6` messages)

> **Honest Scope Disclosure:** This script is a **synthetic structural replay & modeled KV prompt-cache simulation** — it does **not** send requests to a live LLM API or measure GPU VRAM, latency, or downstream task solve rates. It checks exact `tool_use`↔`tool_result` ID pairing and exact retention of `messages[0..1]`. For **live CUDA hardware BPE token counts, real prefill latency (`2.10×` faster), and real `unittest` execution** across `126` live Ollama calls, see [`../contextpress-live-h2h/`](../contextpress-live-h2h/).

---

## Aggregate Results Across `140` Simulated Multi-Turn Agent Requests

| Policy | Est. Cumulative Input Tokens | 5-Final-Turn Sum (`-%`) | Peak Single Turn (`-%`) | Overall KV Prefix Hit % | Post-Overflow Msg Cache % | Post-Overflow 100% Reuse Turns | Modeled KV Tokens (`0.1x` + `1.0x`) | `tool_use`↔`tool_result` Paired | `messages[0..1]` Retained |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **1. Raw Append-Only Baseline** | `6,606,078` | `449,373` (`0.00%`) | `91,808` (`0.00%`) | `93.20%` | `93.78%` | `100.0%` | `1,065,043.5` | `100.0%` | `100.0%` |
| **2. Naive Sliding Window (`messages[-k:]`)** | `1,419,355` (`-78.51%`) | `50,723` (`-88.71%`) | `11,964` (`-86.97%`) | `16.67%` | **`6.06%`** | **`6.4%`** | **`1,206,350.2` (`+13.27%` cost)** | **`94.29%`** | **`10.71%`** |
| **3. Per-Turn Structural Recompress (No Hysteresis)** | `774,512` (`-88.28%`) | `29,565` (`-93.42%`) | `6,277` (`-93.16%`) | `18.43%` | `3.57%` | `0.0%` | `646,011.8` (`-39.34%` cost) | `100.0%` | `100.0%` |
| **4. ContextPress (`v2.6.1` Hysteretic + Pinned Anchor)** | **`1,181,112` (`-82.12%`)** | **`29,565` (`-93.42%`)** | **`11,133` (`-87.87%`)** | **`59.80%`** | **`56.18%`** | **`64.0%`** | **`545,449.2` (`-48.79%` cost)** | **`100.0%`** | **`100.0%`** |

- **Anthropic `1.25×` 5-Minute Cache-Write Surcharge Sensitivity:** Under `0.10x` cached read + `1.25x` cache write pricing, ContextPress remains **`-43.59%` lower cost than raw append-only** and **`-17.39%` lower cost than per-turn recompression** (widening from `-15.57%` at `1.0x` write).

---

## Why Naive Sliding-Window Truncation Busts Provider KV Prompt Caches

1. **Prefix Offset Shift (`6.06%` Post-Overflow Message-History Cache):** Once a session exceeds `12,000` estimated tokens, `messages[-k:]` drops `messages[0]` on **every turn**. Because provider KV caches match byte-exact token prefixes starting at offset `0`, shifting `messages[0]` invalidates the message-history KV cache on every request—forcing `1,182,683` uncached `1.0x` prefill tokens vs. `449,373` on raw append-only.
2. **Broken `tool_use` ↔ `tool_result` Pairing (`94.29%`):** Slicing `messages[-k:]` splits `assistant` `tool_use` blocks from paired `user` `tool_result` blocks (causing HTTP `400 invalid_request_error` on strict schemas) and evicts `messages[0..1]` (`10.71%` retention).
3. **ContextPress High/Low Watermark Hysteresis:** Pins `system + tools + messages[0..1]`, elides interior tool dumps while preserving marked invariant lines, drops `(assistant, user)` pairs atomically (`100.0%` structural pairing), and compacts from `12,000` down to `7,200` estimated tokens (`45` compactions across `140` simulated turns) so intermediate turns append onto a byte-identical cached prefix.
