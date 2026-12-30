# VibeAI `v2.6.1-rc.2` — Local MCP Security & Verification Reference

This public repository hosts the **100% MIT open-source reproducible benchmarks (`140`-turn synthetic KV simulation + `126`-call live CUDA GPU benchmark), drop-in `contextpress_proxy.py`, STDIO MCP server, and standalone free tools** from [Vibe AI Tools](https://vibeaitools.pro), alongside the public verification reference for **`vibeai 2.6.1` (`v2.6.1-rc.2`, CI `52752551675`)** (`84`-tool local Rust stdio JSON-RPC MCP engine) and **`vibevault 1.1.0`** (offline NIST FIPS 203/204/205 vault CLI).

## 1. Public Interactive Verification (`$0`, No Signup)

- **Live Cryptographic Receipt, Pinned SHA-256 Ledger & CIRG CBOM Auditor:** https://vibeaitools.pro/verify/
  - Re-hashes `https://vibeaitools.pro/api/receipt` in browser WebCrypto and verifies its persistent Ed25519 signature (`MCowBQYDK2VwAyEAMi6radZxGVzFcq9UOrfFnO5qMsgFBvFbB7tW/ILBAWg=`).
  - Honest edge attestation disclosure: `pqc_attestation` is explicitly `null` on edge runtimes lacking native WebCrypto ML-DSA; server WebAssembly health is separated into `wasm_runtime_self_check: PASS`.
- **Engineering Research Blog & GEO Corpus (`/blog/` + `/llms-full.txt`):** https://vibeaitools.pro/blog/
- **Interactive Browser Sandbox (0 Bytes Uploaded on Client Tabs):** https://vibeaitools.pro/try/
- **RFC 9116 Vulnerability Disclosure Policy:** https://vibeaitools.pro/.well-known/security.txt

## 2. Highlights in `vibeai 2.6.1-rc.2` (`84` Strict-Schema Local Stdio MCP Tools)

- **Strict `inputSchema` on all `84` Tools + `--profile core` (`-71.9%` Upfront Schema Token Tax):** Validated JSON Schema `properties`/`required` definitions across all `84` tools (`24,920 B`), plus `vibeai mcp --profile core` (`16` essential tools, `7,002 B` — `-71.9%` upfront context reduction), silent `notifications/*`, `ping`, and spec-compliant `isError` handling.
- **Air-Gapped MCP Tool-Poisoning Scanner (`vibeai mcp audit`):** Offline static audit detecting hidden `<IMPORTANT>` prompt injections, invisible Unicode Tag characters (`U+E0000`–`U+E007F`), zero-width obfuscation, BiDi overrides, secret-harvesting paths (`.ssh`, `.aws`, `.env`), and cross-tool shadowing across MCP tool metadata.
- **Real Upstream-Forwarding `vibeai proxy` + `VibeCloak`:** Local HTTP reverse proxy forwarding `/v1/messages` & `/v1/chat/completions` with automatic pre-egress credential redaction.
- **`vibeai mcp discover` (MCP `#83`):** Cross-OS read-only audit of configured MCP servers across Claude Desktop, Claude Code, Cursor, Windsurf, VS Code, Codex, Antigravity, and repo `.mcp.json` files (zero secret echo).
- **`vibeai audit --acs-conformance` (MCP `#84`):** Executable 12-check OWASP Agentic Security (`ASI01`–`ASI10`) + 5-decision ACS + FIDES `Readers` intersection conformance harness.
- **Multi-Ecosystem CISA/NSA 2026 Core CycloneDX 1.7 CBOM (`vibeai cbom`):** Deterministic RFC 4122 v5 `urn:uuid:` `serialNumber`, `Cargo`/`npm`/`Go`/`PyPI` PURLs (zero self-injection), `lifecycles`, `tools.components`, `manufacturer`, `"UNKNOWN"` third-party fallback, and `compositions` Known Unknowns.
- **Non-Blocking Binary DER OID SARIF (`vibeai scan --format sarif`):** Pure-Rust binary DER OID heuristic scanner (`.exe`, `.dll`, `.so`, `.dylib`, `.wasm`, `.node`) emitting non-blocking `warning`/`note` SARIF 2.1.0 rules with `help.text` documenting statically linked library OID tables (`OpenSSL`, `aws-lc-rs`, `BoringSSL`, Go `crypto/x509`).
- **Offline NIST FIPS 203/204/205 Secret Injection (`vibevault 1.1.0`):** Honest `nist-cat5` default profile (with backwards-compatible `cnsa-2.0` KDF parsing), `ML-KEM-1024`, key-committing `XChaCha20-Poly1305` (`SHA3-256` CTX), 2-tier Cat-3 `SLH-DSA-SHAKE-192s` Root + `ML-DSA-65` Leaf + `--verify-mode zero-algebra-only` kill-switch, and in-memory `vibevault exec-env` (`pqcrypto-hqc` excluded under `RUSTSEC-2026-0168`).
- **Honest Verification & `#![forbid(unsafe_code)]` Scope:** `272/272` combined Rust release tests, `51/51` Z3 `5.4.1` `PROVED_UNSAT` SMT invariant models (distinct from Rust-to-LLVM code proofs), and `8/8` exhaustive finite-state kernel checks. `#![forbid(unsafe_code)]` is enforced at crate root across `vibeai-kernel`, `vibeai-crypto`, `vibeai-runtime`, `vibeai-dimb`, `vibeai-v3-bridge`, `vibevault-cli`, `vibeai-qmath`, `vibeai-shield`, and `vibeai-shield-wasm` (explicitly excluding `vibeai-sandbox` for OS/WASI process isolation FFI).
