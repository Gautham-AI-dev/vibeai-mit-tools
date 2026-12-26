# VibeAI Open Benchmarks & Free MIT Agent Tools (`v2.6.1`)

[![Verify MIT Benchmarks & Tools](https://github.com/Gautham-AI-dev/vibeai-mit-tools/actions/workflows/verify-mit-suite.yml/badge.svg)](https://github.com/Gautham-AI-dev/vibeai-mit-tools/actions/workflows/verify-mit-suite.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-10B981.svg)](LICENSE)
[![Zero Dependencies](https://img.shields.io/badge/Python_3.10+-Zero_External_Deps-2563EB.svg)](benchmarks/contextpress-v261/benchmark_contextpress.py)

Reproducible **MIT-licensed benchmarks** and **zero-dependency local CLI tools** for AI coding agents (**Claude Code, Codex, Cursor, Windsurf, VS Code, Antigravity, and local Ollama**), maintained by [Vibe AI Tools](https://vibeaitools.pro/verify/).

---

## 1. Reproducible 140-Turn KV Prompt-Cache Benchmark (`benchmarks/contextpress-v261/`)

> **Key Finding (`python -I benchmark_contextpress.py`):** Modeling standard `0.10x` cached-prefix + `1.00x` uncached-suffix provider pricing across **140 multi-turn SWE tool-calling requests** (`5` trajectories × `28` turns), **naive sliding-window truncation (`messages[-k:]`) shrinks raw tokens `-78.51%` yet INCREASES effective KV-weighted API cost by `+13.27%`** (and breaks `tool_use`↔`tool_result` pairing on `5.71%` of turns). Hysteretic ContextPress cuts raw tokens **`-82.12%`**, keeps **`56.18%`** post-overflow message-history token caching (**`64.0%`** 100%-prefix-reuse turns), preserves **`100.0%`** tool-pair & task-spec validity, and reduces effective KV-weighted cost by **`+48.79%`**.

| Policy | Cumulative Input Tokens | Final-Turn Sum (Peak) | Overall KV Prefix Hit % | Post-Overflow Msg Cache % | Post-Overflow 100% Reuse Turns | Effective KV Tokens (`0.1x` + `1.0x`) | `tool_use`↔`tool_result` Valid | Task Spec Retained |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **1. Raw Append-Only Baseline** | `6,606,078` | `449,373` (`91,808`) | `93.20%` | `93.78%` | `100.0%` | `1,065,043.5` | `100.0%` | `100.0%` |
| **2. Naive Sliding Window (`messages[-k:]`)** | `1,419,355` (`-78.51%`) | `50,723` (`11,964`) | `16.67%` | **`6.06%`** | **`6.4%`** | **`1,206,350.2` (`-13.27%` saved)** | **`94.29%`** | **`10.71%`** |
| **3. Per-Turn Recompress (No Hysteresis)** | `774,512` (`-88.28%`) | `29,565` (`6,277`) | `18.43%` | `3.57%` | `0.0%` | `646,011.8` (`+39.34%` saved) | `100.0%` | `100.0%` |
| **4. ContextPress (`v2.6.1` Hysteretic + Pinned Anchor)** | **`1,181,112` (`-82.12%`)** | **`29,565` (`11,133`)** | **`59.80%`** | **`56.18%`** | **`64.0%`** | **`545,449.2` (`+48.79%` saved)** | **`100.0%`** | **`100.0%`** |

### Reproduce Locally in 10 Seconds (Zero Dependencies)

```bash
git clone https://github.com/Gautham-AI-dev/vibeai-mit-tools.git
cd vibeai-mit-tools/benchmarks/contextpress-v261
sha256sum -c SHA256SUMS.txt
python -I benchmark_contextpress.py
```

- **Honest Scope Disclosure:** Deterministic structural compression & KV-prefix stability benchmark. Downstream stochastic LLM generation quality requires separate live model evaluation (try our live browser 3B showdown at [vibeaitools.pro/try/?tab=live3b](https://vibeaitools.pro/try/?tab=live3b)).
- **Interactive HTML Report:** https://vibeaitools.pro/benchmarks/contextpress-v261/

---

## 2. Three Free `$0` MIT Standalone Developer Tools

| Tool | Purpose | Verification | Repository / Path |
| :--- | :--- | :--- | :--- |
| **`PanelForge v1.1.0`** | Multi-agent delegated subject-expert research panel (`Sequential` → `Parallel` → `Loop` Adversarial Critic on Google ADK + Python stdlib) with read-only repo doc-impact advisor (`DOC_UPDATE_SUGGESTIONS.md`). | `13/13 PASS` (`python -I -m unittest discover -s tests -v`) | [`./panel-forge/`](panel-forge/) |
| **`ManifestGuard v1.1.0`** | Offline zero-dependency Python AST, leaked-secret, stub/TODO, and SHA-256 manifest-drift pre-push auditor (`<10 ms`). | `7/7 PASS` (`sha256: 26b508505b64...`) | [Gautham-AI-dev/manifest-guard](https://github.com/Gautham-AI-dev/manifest-guard) |
| **`RelaySwitch v1.1.0`** | Cross-OS 5-field `AGENTS.md` + `STATUS.md` handoff packet generator to switch cleanly between Claude Code, Codex, Cursor, Antigravity, and Ollama when hitting session limits (no quota bypassing). | `5/5 PASS` (`sha256: babe7e442130...`) | [Gautham-AI-dev/relay-switch](https://github.com/Gautham-AI-dev/relay-switch) |

---

## 3. Local MCP Security Engine & Public Verification Ledger (`vibeai 2.6.1`)

Need native local MCP guardrails, cross-client MCP discovery (`vibeai mcp discover` across 7+ AI IDEs), executable OWASP `ASI01`–`ASI10` conformance (`vibeai audit --acs-conformance`), CISA 2026 core CycloneDX 1.7 CBOM, non-blocking binary DER OID SARIF scanning, or offline NIST FIPS 203/204/205 in-memory secret injection (`vibevault exec-env`)?

- **Technical Architecture & `#![forbid(unsafe_code)]` Scope:** [`docs/MCP_SECURITY_AND_VERIFICATION_V261.md`](docs/MCP_SECURITY_AND_VERIFICATION_V261.md)
- **Live Browser WebCrypto Verification & Pinned SHA-256 Ledger:** https://vibeaitools.pro/verify/
- **Browser Sandbox (`$0`, No Signup):** https://vibeaitools.pro/try/
- **RFC 9116 Security Policy:** https://vibeaitools.pro/.well-known/security.txt

## License

All code, fixtures, and documentation in this repository are released under the [MIT License](LICENSE).
