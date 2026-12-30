# VibeAI MIT MCP Server & 140-Turn KV Prompt-Cache Benchmark (`v2.6.1`)

[![Verify MIT Benchmarks & Tools](https://github.com/Gautham-AI-dev/vibeai-mit-tools/actions/workflows/verify-mit-suite.yml/badge.svg)](https://github.com/Gautham-AI-dev/vibeai-mit-tools/actions/workflows/verify-mit-suite.yml)
[![vibeai-mit-tools MCP server](https://glama.ai/mcp/servers/Gautham-AI-dev/vibeai-mit-tools/badges/score.svg)](https://glama.ai/mcp/servers/Gautham-AI-dev/vibeai-mit-tools)
[![License: MIT](https://img.shields.io/badge/License-MIT-10B981.svg)](LICENSE)
[![Zero Dependencies](https://img.shields.io/badge/Python_3.10+-Zero_External_Deps-2563EB.svg)](vibeai_mit_mcp.py)

Zero-dependency **local Python STDIO MCP server (`vibeai_mit_mcp.py`)**, **reproducible 140-turn KV prompt-cache benchmark**, and **standalone MIT CLI tools** for AI coding agents (**Claude Code, Claude Desktop, Codex, Cursor, Windsurf, VS Code, Antigravity, and local Ollama**), maintained by [Vibe AI Tools](https://vibeaitools.pro/verify/).

---

## Quick Start — Local STDIO MCP Server (`vibeai_mit_mcp.py`)

Requires only **Python 3.10+** (`dependencies = []`, 100% read-only local tools, zero telemetry, zero secret echo):

```json
{
  "mcpServers": {
    "vibeai-mit": {
      "command": "python",
      "args": ["-I", "/path/to/vibeai-mit-tools/vibeai_mit_mcp.py"]
    }
  }
}
```

### 5 Included Read-Only MCP Tools
1. **`discover_local_mcp_configs`** — Audits `.mcp.json` / `.cursor/mcp.json` / `.vscode/mcp.json` (and optional IDE user configs) for inline plaintext secret env vars and unpinned ephemeral `npx -y` commands (**never echoes secret values**).
2. **`simulate_kv_cache_policy`** — Simulates multi-turn context policies (`raw_append_only`, `naive_sliding_window` `messages[-k:]`, and `hysteretic_contextpress`) under `0.1x` cached-prefix + `1.0x` uncached-suffix KV prompt-cache pricing.
3. **`audit_repo_manifest_hygiene`** — Pre-push repository scan for accidental inline credentials, `TODO`/`FIXME` stubs, and deterministic SHA-256 file manifests.
4. **`render_agent_handoff_packet`** — Generates a deterministic 5-field `AGENTS.md` / `STATUS.md` continuity packet to switch cleanly across AI coding agents when hitting session limits.
5. **`plan_expert_research_panel`** — Builds a delegated multi-agent research panel topology (`Sequential` → `Parallel` Specialist Seats → `Loop` Adversarial Critic) plus a read-only list of project docs to review if accepted.

### Try Online on Glama MCP Directory & Inspector

You can inspect `vibeai-mit-tools` before installing it locally on the [Glama MCP Server Directory](https://glama.ai/mcp/servers/Gautham-AI-dev/vibeai-mit-tools):
- Browse all 5 read-only MCP tool schemas and inspect the repository's security, license, and container quality score at https://glama.ai/mcp/servers/Gautham-AI-dev/vibeai-mit-tools
- Test tool calls interactively online using [Glama MCP Inspector](https://glama.ai/mcp/inspector)

---

## Reproducible 140-Turn Synthetic KV Prompt-Cache Simulation (`benchmarks/contextpress-v261/`)

![ContextPress 140-Turn Synthetic KV Prompt-Cache Simulation](assets/ph-slide-1-kv-benchmark.png)

> **Key Simulation Finding (`python -I benchmark_contextpress.py`):** Across **140 simulated SWE tool-calling requests** (`5` deterministic synthetic trajectories × `28` turns; tokens estimated via `ceil(utf8_json_bytes / 4)`), under modeled `0.10x` cached-prefix + `1.00x` uncached-suffix pricing, **naive sliding-window truncation (`messages[-k:]`) cuts estimated raw tokens `-78.51%` yet INCREASES modeled input cost by `+13.27%`** (and breaks `tool_use`↔`tool_result` pairing on `5.71%` of turns). Hysteretic ContextPress reduces **estimated total input tokens by `-82.12%` (`6,606,078 → 1,181,112`)**, **5-final-turn sum by `-93.42%` (`449,373 → 29,565`)**, and **peak single turn by `-87.87%` (`91,808 → 11,133`)**, while reducing **modeled `0.10x` KV cost by `-48.79%` vs. raw append-only** and **`-15.57%` vs. per-turn recompression** (`545,449` vs. `646,012` modeled tokens — widening to **`-17.39%`** under a `1.25x` 5-min cache-write surcharge) with **`100.0%`** `tool_use`↔`tool_result` pairing and `messages[0..1]` retention.

| Policy | Est. Cumulative Input Tokens | 5-Final-Turn Sum (`-%`) | Peak Single Turn (`-%`) | Overall KV Prefix Hit % | Post-Overflow Msg Cache % | Post-Overflow 100% Reuse Turns | Modeled KV Tokens (`0.1x` + `1.0x`) | `tool_use`↔`tool_result` Paired | `messages[0..1]` Retained |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **1. Raw Append-Only Baseline** | `6,606,078` | `449,373` (`0.00%`) | `91,808` (`0.00%`) | `93.20%` | `93.78%` | `100.0%` | `1,065,043.5` | `100.0%` | `100.0%` |
| **2. Naive Sliding Window (`messages[-k:]`)** | `1,419,355` (`-78.51%`) | `50,723` (`-88.71%`) | `11,964` (`-86.97%`) | `16.67%` | **`6.06%`** | **`6.4%`** | **`1,206,350.2` (`+13.27%` cost)** | **`94.29%`** | **`10.71%`** |
| **3. Per-Turn Recompress (No Hysteresis)** | `774,512` (`-88.28%`) | `29,565` (`-93.42%`) | `6,277` (`-93.16%`) | `18.43%` | `3.57%` | `0.0%` | `646,011.8` (`-39.34%` cost) | `100.0%` | `100.0%` |
| **4. ContextPress (`v2.6.1` Hysteretic + Pinned Anchor)** | **`1,181,112` (`-82.12%`)** | **`29,565` (`-93.42%`)** | **`11,133` (`-87.87%`)** | **`59.80%`** | **`56.18%`** | **`64.0%`** | **`545,449.2` (`-48.79%` cost)** | **`100.0%`** | **`100.0%`** |

```bash
git clone https://github.com/Gautham-AI-dev/vibeai-mit-tools.git
cd vibeai-mit-tools/benchmarks/contextpress-v261
sha256sum -c SHA256SUMS.txt
python -I benchmark_contextpress.py
```

- **Honest Scope & Methodology Disclosure:** Synthetic 140-turn replay (`ceil(bytes/4)` estimated tokens, modeled `0.10x` cached / `1.00x` uncached input cost; does not send live API requests or measure GPU VRAM, latency, or downstream LLM task solve rate). Checks `tool_use`↔`tool_result` ID pairing and exact retention of `messages[0..1]`. Live model evaluations are published below (`benchmarks/contextpress-live-h2h/`), on our [Engineering Research Blog](https://vibeaitools.pro/blog/), and on the [`/verify/` ledger](https://vibeaitools.pro/verify/).
- **Interactive HTML Report:** https://vibeaitools.pro/benchmarks/contextpress-v261/

---

## Reproducible 126-Request Live CUDA GPU Head-to-Head Coding Benchmark (`benchmarks/contextpress-live-h2h/`)

![126-Request Live CUDA GPU Head-to-Head Benchmark](assets/ph-slide-3-live-gpu-benchmark.png)

To complement the 140-turn synthetic simulation with **real hardware BPE token counts, real CUDA GPU prefill latency, and real `python -I -m unittest` execution**, [`benchmarks/contextpress-live-h2h/run_live_h2h_benchmark.py`](benchmarks/contextpress-live-h2h/run_live_h2h_benchmark.py) runs **126 live Ollama `/api/chat` requests** (`6` held-out Python systems tasks × `7` live coding/repair turns × `3` policies) on `qwen2.5-coder:3b` (`NVIDIA GeForce RTX 3050 4 GB`, `OLLAMA_KV_CACHE_TYPE=f16`, `temperature=0.0`, `seed=42`, `num_ctx=8192`):

| Policy (`126` Live LLM Requests) | Held-Out `unittest` Pass Rate | Compactions (`42` Turns) | Real BPE Prompt Tokens (`-%`) | Final-Turn Sum (`-%`) | Real CUDA Prefill Time (`Speedup`) | Modeled `0.10x` KV Cost | Modeled `1.25x` Write KV Cost |
| :--- | :---: | :---: | ---: | ---: | ---: | ---: | ---: |
| **1. `full_history`** | `1 / 6` (`16.67%`) | `0` | `192,079` (`0.00%`) | `44,991` (peak `8,126`) | `94,622.3 ms` (`1.00×`) | `64,290.7` | `76,813.7` |
| **2. `tool_safe_sliding_window`** | `1 / 6` (`16.67%`) | `24` | `118,467` (`-38.32%`) | `19,565` (`-56.51%`) | `86,209.6 ms` (`1.10×`) | **`96,566.4` (`+50.20%` worse)** | **`120,099.5` (`+56.35%` worse)** |
| **3. `contextpress_hysteretic`** | **`1 / 6` (`16.67%`)** | **`14`** | **`100,156` (`-47.86%`)** | **`18,062` (`-59.85%`)** | **`45,035.4 ms` (`2.10×` faster)** | **`58,305.1` (`-9.31%` vs Full / `-39.62%` vs Sliding)** | **`71,718.8` (`-6.63%` vs Full / `-40.28%` vs Sliding)** |

- **Raw Receipt:** [`benchmarks/contextpress-live-h2h/LIVE_H2H_RESULTS.json`](benchmarks/contextpress-live-h2h/LIVE_H2H_RESULTS.json) (`sha256: e59fc1e9d6d31be6dda086ff4f57b5002156c2673a94712ae10d991eb78045e5`).
- **Full Technical Write-Up (including why `OLLAMA_KV_CACHE_TYPE=q4_0` breaks 2-KV-head GQA code generation):** https://vibeaitools.pro/blog/kv-cache-sliding-window-vs-hysteretic-compaction/

---

## Drop-In Local HTTP ContextPress & Secret-Masking Proxy (`contextpress_proxy.py`)

Point `ANTHROPIC_BASE_URL`, `OPENAI_BASE_URL`, or local Ollama clients at [`contextpress_proxy.py`](contextpress_proxy.py) (`Python 3.10+` stdlib, zero external dependencies) for automatic hysteretic KV compaction, atomic `tool_use`↔`tool_result` / `tool_calls`↔`tool` preservation, and pre-egress `VibeCloak` credential masking:

```bash
python -I contextpress_proxy.py --upstream https://api.anthropic.com --port 8787
# Or against local Ollama:
python -I contextpress_proxy.py --upstream http://127.0.0.1:11434 --port 8787
```

---

## Companion Standalone `$0` MIT Tools & Native Rust Pro Engine (`vibeai 2.6.1`)

| Project | Description | Verification | Link |
| :--- | :--- | :--- | :--- |
| **`PanelForge v1.1.0`** | Google ADK + Python stdlib multi-agent expert research panel + read-only repo doc-impact advisor (`DOC_UPDATE_SUGGESTIONS.md`). | `13/13 PASS` | [`./panel-forge/`](panel-forge/) |
| **`ManifestGuard v1.2.0`** | Zero-dependency Python zero-echo secret leak, AST stub/TODO, SHA256SUMS, and manifest-drift pre-push CLI. | `10/10 PASS` | [Gautham-AI-dev/manifest-guard](https://github.com/Gautham-AI-dev/manifest-guard) |
| **`RelaySwitch v1.1.0`** | Cross-OS 5-field `AGENTS.md` + `STATUS.md` handoff CLI for switching AI coding agents cleanly at session limits. | `5/5 PASS` | [Gautham-AI-dev/relay-switch](https://github.com/Gautham-AI-dev/relay-switch) |
| **`vibeai 2.6.1` & `vibevault 1.1.0`** | Native 4-OS Rust MCP security engine (`84` tools, OWASP `ASI01`–`ASI10` conformance, CISA 2026 core CycloneDX 1.7 CBOM, binary DER OID SARIF, NIST FIPS 203/204/205 PQC vault). | `272/272` Rust · `51/51` Z3 | [Public Verification Ledger (`/verify/`)](https://vibeaitools.pro/verify/) |

## License, Security & Privacy

Released under the [MIT License](LICENSE). Zero telemetry or outbound network calls by default (`openWorldHint: false`). Privacy policy: https://vibeaitools.pro/privacy/ · RFC 9116 vulnerability disclosure: https://vibeaitools.pro/.well-known/security.txt.
