# VibeAI `v2.6.1 GA` — Local MCP Security & Verification Reference

This public repository hosts the **100% MIT open-source reproducible benchmarks and standalone free tools** from [Vibe AI Tools](https://vibeaitools.pro), alongside the public verification reference for the **`vibeai 2.6.1`** (`84`-tool local Rust stdio JSON-RPC MCP engine) and **`vibevault 1.1.0`** (offline NIST FIPS 203/204/205 vault CLI).

## 1. Public Interactive Verification (`$0`, No Signup)

- **Live Cryptographic Receipt & CIRG CBOM Auditor:** https://vibeaitools.pro/verify/
  - Re-hashes `https://vibeaitools.pro/api/receipt` in browser WebCrypto and verifies its persistent Ed25519 signature (`MCowBQYDK2VwAyEAMi6radZxGVzFcq9UOrfFnO5qMsgFBvFbB7tW/ILBAWg=`).
  - Honest edge attestation disclosure: `pqc_attestation` is explicitly `null` on edge runtimes lacking native WebCrypto ML-DSA; server WebAssembly health is separated into `wasm_runtime_self_check: PASS`.
- **Interactive Browser Sandbox (0 Bytes Uploaded on Client Tabs):** https://vibeaitools.pro/try/
- **RFC 9116 Vulnerability Disclosure Policy:** https://vibeaitools.pro/.well-known/security.txt

## 2. Highlights in `vibeai 2.6.1` (84 Local Stdio MCP Tools)

- **`vibeai mcp discover` (MCP `#83`):** Cross-OS read-only audit of configured MCP servers across Claude Desktop, Claude Code, Cursor, Windsurf, VS Code, Codex, Antigravity, and repo `.mcp.json` files (zero secret echo).
- **`vibeai audit --acs-conformance` (MCP `#84`):** Executable 12-check OWASP Agentic Security (`ASI01`–`ASI10`) + 5-decision ACS + FIDES `Readers` intersection conformance harness.
- **CISA/NSA 2026 Core CycloneDX 1.7 CBOM (`vibeai cbom`):** Deterministic RFC 4122 v5 `urn:uuid:` `serialNumber`, `lifecycles`, `tools.components`, `manufacturer`, `pkg:cargo/...` `purl`, `"UNKNOWN"` third-party fallback, and `compositions` Known Unknowns.
- **Non-Blocking Binary DER OID SARIF (`vibeai scan --format sarif`):** Pure-Rust binary DER OID heuristic scanner (`.exe`, `.dll`, `.so`, `.dylib`, `.wasm`, `.node`) emitting non-blocking `warning`/`note` SARIF 2.1.0 rules with `help.text` documenting statically linked library OID tables (`OpenSSL`, `aws-lc-rs`, `BoringSSL`, Go `crypto/x509`).
- **Offline NIST FIPS 203/204/205 Secret Injection (`vibevault 1.1.0`):** `ML-KEM-1024`, key-committing `XChaCha20-Poly1305` (`SHA3-256` CTX), 2-tier Cat-3 `SLH-DSA-SHAKE-192s` Root + `ML-DSA-65` Leaf + `--verify-mode zero-algebra-only` kill-switch, and in-memory `vibevault exec-env` (`pqcrypto-hqc` excluded under `RUSTSEC-2026-0168`).
- **Verbatim `#![forbid(unsafe_code)]` Scope:** Enforced at crate root across `vibeai-kernel`, `vibeai-crypto`, `vibeai-runtime`, `vibeai-dimb`, `vibeai-v3-bridge`, `vibevault-cli`, `vibeai-qmath`, `vibeai-shield`, and `vibeai-shield-wasm` (explicitly excluding `vibeai-sandbox` for OS/WASI process isolation FFI).
