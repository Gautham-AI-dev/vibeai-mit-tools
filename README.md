# VibeAI MIT MCP Server & 140-Turn KV Prompt-Cache Benchmark (`v2.6.1`)

[![Verify MIT Benchmarks & Tools](https://github.com/Gautham-AI-dev/vibeai-mit-tools/actions/workflows/verify-mit-suite.yml/badge.svg)](https://github.com/Gautham-AI-dev/vibeai-mit-tools/actions/workflows/verify-mit-suite.yml)
[![vibeai-mit-tools MCP server](https://glama.ai/mcp/servers/Gautham-AI-dev/vibeai-mit-tools/badges/score.svg)](https://glama.ai/mcp/servers/Gautham-AI-dev/vibeai-mit-tools)
[![License: MIT](https://img.shields.io/badge/License-MIT-10B981.svg)](LICENSE)
[![Indexed on TensorBlock MCP Index](https://mcp-index.tensorblock.co/v1/servers/github-gautham-ai-dev-vibeai-mit-tools-51779d88/badge.svg)](https://www.tensorblock.co/mcp/servers/github-gautham-ai-dev-vibeai-mit-tools-51779d88)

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

## Reproducible 140-Turn KV Prompt-Cache Benchmark (`benchmarks/contextpress-v261/`)

> **Key Finding (`python -I benchmark_contextpress.py`):** Modeling standard `0.10x` cached-prefix + `1.00x` uncached-suffix provider pricing across **140 multi-turn SWE tool-calling requests** (`5` trajectories × `28` turns), **naive sliding-window truncation (`messages[-k:]`) shrinks raw tokens `-78.51%` yet INCREASES effective KV-weighted API cost by `+13.27%`** (and breaks `tool_use`↔`tool_result` pairing on `5.71%` of turns). Hysteretic ContextPress cuts raw tokens **`-82.12%`**, keeps **`56.18%`** post-overflow message-history token caching (**`64.0%`** 100%-prefix-reuse turns), preserves **`100.0%`** tool-pair & task-spec validity, and reduces effective KV-weighted cost by **`+48.79%`**.

| Policy | Cumulative Input Tokens | Final-Turn Sum (Peak) | Overall KV Prefix Hit % | Post-Overflow Msg Cache % | Post-Overflow 100% Reuse Turns | Effective KV Tokens (`0.1x` + `1.0x`) | `tool_use`↔`tool_result` Valid | Task Spec Retained |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **1. Raw Append-Only Baseline** | `6,606,078` | `449,373` (`91,808`) | `93.20%` | `93.78%` | `100.0%` | `1,065,043.5` | `100.0%` | `100.0%` |
| **2. Naive Sliding Window (`messages[-k:]`)** | `1,419,355` (`-78.51%`) | `50,723` (`11,964`) | `16.67%` | **`6.06%`** | **`6.4%`** | **`1,206,350.2` (`-13.27%` saved)** | **`94.29%`** | **`10.71%`** |
| **3. Per-Turn Recompress (No Hysteresis)** | `774,512` (`-88.28%`) | `29,565` (`6,277`) | `18.43%` | `3.57%` | `0.0%` | `646,011.8` (`+39.34%` saved) | `100.0%` | `100.0%` |
| **4. ContextPress (`v2.6.1` Hysteretic + Pinned Anchor)** | **`1,181,112` (`-82.12%`)** | **`29,565` (`11,133`)** | **`59.80%`** | **`56.18%`** | **`64.0%`** | **`545,449.2` (`+48.79%` saved)** | **`100.0%`** | **`100.0%`** |

```bash
git clone https://github.com/Gautham-AI-dev/vibeai-mit-tools.git
cd vibeai-mit-tools/benchmarks/contextpress-v261
sha256sum -c SHA256SUMS.txt
python -I benchmark_contextpress.py
```

- **Honest Scope Disclosure:** Deterministic structural compression & KV-prefix stability benchmark. Downstream stochastic LLM generation quality requires separate live model evaluation ([try live 3B A/B execution in browser](https://vibeaitools.pro/try/?tab=live3b)).
- **Interactive HTML Report:** https://vibeaitools.pro/benchmarks/contextpress-v261/

---

## Companion Standalone `$0` MIT Tools & Native Rust Pro Engine (`vibeai 2.6.1`)

| Project | Description | Verification | Link |
| :--- | :--- | :--- | :--- |
| **`PanelForge v1.1.0`** | Google ADK + Python stdlib multi-agent expert research panel + read-only repo doc-impact advisor (`DOC_UPDATE_SUGGESTIONS.md`). | `13/13 PASS` | [`./panel-forge/`](panel-forge/) |
| **`ManifestGuard v1.1.0`** | Zero-dependency Python AST, leaked-secret, stub/TODO, and SHA-256 manifest-drift pre-push CLI (`<10 ms`). | `7/7 PASS` | [Gautham-AI-dev/manifest-guard](https://github.com/Gautham-AI-dev/manifest-guard) |
| **`RelaySwitch v1.1.0`** | Cross-OS 5-field `AGENTS.md` + `STATUS.md` handoff CLI for switching AI coding agents cleanly at session limits. | `5/5 PASS` | [Gautham-AI-dev/relay-switch](https://github.com/Gautham-AI-dev/relay-switch) |
| **`vibeai 2.6.1` & `vibevault 1.1.0`** | Native 4-OS Rust MCP security engine (`84` tools, OWASP `ASI01`–`ASI10` conformance, CISA 2026 core CycloneDX 1.7 CBOM, binary DER OID SARIF, NIST FIPS 203/204/205 PQC vault). | `272/272` Rust · `51/51` Z3 | [Public Verification Ledger (`/verify/`)](https://vibeaitools.pro/verify/) |

## License

Released under the [MIT License](LICENSE). Vulnerability disclosure follows RFC 9116 at https://vibeaitools.pro/.well-known/security.txt.
