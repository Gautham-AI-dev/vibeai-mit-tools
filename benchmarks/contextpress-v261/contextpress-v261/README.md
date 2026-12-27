# ContextPress Deterministic Prefix-Cache Stability & Compression-Ratio Benchmark (`v2.6.1`)

- **License:** `MIT` (100% public, zero third-party dependencies)
- **One-Command Reproduction:** `python -I benchmark_contextpress.py`
- **Raw Multi-Turn Fixtures:** `fixtures/multiturn_swe_trajectories.json` (`SHA-256: 9cfdd1bb73c560fde77532e699576f4e578f9497b5fa4933109fb5a07922a403`)
- **Machine-Readable Output:** `BENCHMARK_RESULTS.json`
- **Workload:** `5` multi-turn software-engineering trajectories × `28` tool-calling turns = **`140` API turns** (`high_watermark = 12,000` tokens, `low_watermark = 7,200` tokens, `keep_recent = 6` messages)

> **Honest Scope Disclosure:** Deterministic structural compression & KV-prefix stability benchmark. Measures token reduction, byte-exact consecutive-turn prefix cache hit ratio, KV-weighted effective token cost (0.1x cached + 1.0x uncached), tool_use/tool_result pairing validity, and initial task-anchor retention. Downstream stochastic LLM output quality requires separate live model evaluation.

---

## Aggregate Results Across `140` Multi-Turn Agent Requests

| Policy | Cumulative Input Tokens | Final-Turn Tokens (Sum) | Overall KV Prefix Cache Hit % | Post-Overflow Msg-History Token Cache % | Post-Overflow 100% Prefix-Reuse Turns | Effective KV-Weighted Tokens (`0.1x` cached + `1.0x` uncached) | `tool_use`↔`tool_result` Validity | Initial Task Spec Retained |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **1. Raw Append-Only Baseline** | `6,606,078` | `449,373` | `93.20%` | `93.78%` | `100.0%` | `1,065,043.5` | `100.0%` | `100.0%` |
| **2. Naive Sliding Window (`messages[-k:]`)** | `1,419,355` (`-78.51%`) | `50,723` (`-88.71%`) | `16.67%` | **`6.06%`** | **`6.4%`** | `1,206,350.2` (`-13.27%` saved) | **`94.3%`** | **`10.7%`** |
| **3. Per-Turn Structural Recompress (No Hysteresis)** | `774,512` (`-88.28%`) | `29,565` (`-93.42%`) | `18.43%` | `3.57%` | `0.0%` | `646,011.8` (`+39.34%` saved) | `100.0%` | `100.0%` |
| **4. ContextPress (`v2.6.1` Hysteretic + Pinned Anchor)** | **`1,181,112` (`-82.12%`)** | **`29,565` (`-93.42%`)** | **`59.80%`** | **`56.18%`** | **`64.0%`** | **`545,449.2` (`+48.79%` saved)** | **`100.0%`** | **`100.0%`** |

---

## Why Naive Sliding-Window Truncation Busts Provider KV Prompt Caches

1. **Prefix Offset Shift (`0%` Post-Overflow Message-Prefix Reuse):** Once a session exceeds `12,000` tokens, `messages[-k:]` drops `messages[0]` on **every turn**. Because provider KV caches match byte-exact token prefixes starting at offset `0`, shifting `messages[0]` invalidates 100% of the message-history KV cache on every request—forcing full `1.0x` uncached prefill of the entire sliding window (`1,182,683` uncached tokens vs. `449,373` on raw append-only!).
2. **Broken `tool_use` ↔ `tool_result` Pairing:** Slicing `messages[-k:]` splits `assistant` `tool_use` blocks from their paired `user` `tool_result` blocks (`94.3%` valid requests; the rest fail with HTTP `400 invalid_request_error` on strict Anthropic/OpenAI schemas) and discards `messages[0..2]` (`10.7%` post-overflow retention of the user's original task specification).
3. **ContextPress High/Low Watermark Hysteresis:** ContextPress pins `system + tools + messages[0..2]`, elides interior tool dumps while preserving `CRITICAL_INVARIANT` / `SECURITY_LAW` lines, drops `(assistant, user)` pairs atomically (`100.0%` structural tool-pair validity), and compacts from `12,000` down to `7,200` tokens (`45` total compactions across `140` turns) so intermediate turns append cleanly onto a byte-identical cached prefix.
