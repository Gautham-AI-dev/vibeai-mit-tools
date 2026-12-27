# Security Policy

## Reporting a Vulnerability

Please report security issues privately in accordance with our RFC 9116 policy at:

- **Email:** `security@vibeaitools.pro`
- **Canonical RFC 9116 Policy:** https://vibeaitools.pro/.well-known/security.txt
- **Public Verification Ledger:** https://vibeaitools.pro/verify/

## Security Design Principles (`vibeai-mit-mcp`)

- **Zero External Dependencies:** Pure Python 3.10+ standard library (`dependencies = []`).
- **Read-Only Local Inspection:** Never echoes secret values when scanning `.mcp.json` or repository files; never transmits telemetry or repository contents over the network.
- **Non-Root Container Execution:** Ships with an unprivileged `appuser` (`UID 10001`) `Dockerfile`.
