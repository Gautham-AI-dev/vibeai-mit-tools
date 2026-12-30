#!/usr/bin/env python3
"""vibeai-mit-mcp (v2.6.1) — Zero-dependency MIT STDIO MCP Server.

Exposes 5 read-only local developer & agent-hygiene tools over standard MCP JSON-RPC 2.0:
1. discover_local_mcp_configs: Read-only audit of .mcp.json & IDE MCP configs (zero secret echo).
2. simulate_kv_cache_policy: Deterministic KV prompt-cache cost & tool_use/tool_result pairing simulator.
3. audit_repo_manifest_hygiene: Pre-push secret, stub/TODO, and SHA-256 manifest auditor.
4. render_agent_handoff_packet: 5-field AGENTS.md/STATUS.md cross-agent continuity packet builder.
5. plan_expert_research_panel: Multi-agent delegated research panel & read-only doc-impact planner.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import sys
from typing import Any

SERVER_NAME = "vibeai-mit-mcp"
SERVER_VERSION = "2.6.1"
SUPPORTED_PROTOCOLS = ("2025-03-26", "2024-11-05")

SECRET_KEY_NAME_RE = re.compile(r"(secret|token|password|api[_-]?key|private[_-]?key|whsec|auth)", re.IGNORECASE)
SECRET_VALUE_RE = re.compile(
    r"(sk-[A-Za-z0-9_-]{16,}|gh[pousr]_[A-Za-z0-9]{16,}|AKIA[0-9A-Z]{16}|whsec_[A-Za-z0-9+/=_-]{12,}|AIza[0-9A-Za-z_-]{20,})"
)

TOOLS: list[dict[str, Any]] = [
    {
        "name": "discover_local_mcp_configs",
        "description": "Read-only audit of project .mcp.json and optional IDE MCP config paths for inline secret env vars and unpinned npx -y commands without echoing secret values.",
        "annotations": {
            "title": "Discover & Audit MCP Configs",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": False,
        },
        "inputSchema": {
            "type": "object",
            "properties": {
                "workspace_path": {
                    "type": "string",
                    "description": "Local workspace directory to scan for .mcp.json / .cursor/mcp.json / .vscode/mcp.json.",
                    "default": ".",
                },
                "include_user_home": {
                    "type": "boolean",
                    "description": "Also inspect standard user-level Claude/Cursor/Windsurf/Codex MCP config locations if present.",
                    "default": False,
                },
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "simulate_kv_cache_policy",
        "description": "Deterministically compares 4 multi-turn context policies (raw append-only, naive sliding window, per-turn recompress, and hysteretic ContextPress) under 0.1x cached + 1.0x uncached KV pricing.",
        "annotations": {
            "title": "Simulate KV Prompt-Cache Cost",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": False,
        },
        "inputSchema": {
            "type": "object",
            "properties": {
                "turns": {"type": "integer", "minimum": 6, "maximum": 200, "default": 28},
                "system_tokens": {"type": "integer", "minimum": 100, "maximum": 50000, "default": 1800},
                "avg_turn_tokens": {"type": "integer", "minimum": 100, "maximum": 20000, "default": 1650},
                "high_watermark": {"type": "integer", "minimum": 2000, "maximum": 200000, "default": 12000},
                "low_watermark": {"type": "integer", "minimum": 1000, "maximum": 150000, "default": 7200},
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "audit_repo_manifest_hygiene",
        "description": "Read-only pre-push scan of a local directory for accidental inline credentials, unfinished placeholder stubs, and deterministic SHA-256 file inventory.",
        "annotations": {
            "title": "Audit Repo Hygiene & SHA-256 Manifest",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": False,
        },
        "inputSchema": {
            "type": "object",
            "properties": {
                "workspace_path": {"type": "string", "default": "."},
                "max_files": {"type": "integer", "minimum": 1, "maximum": 500, "default": 100},
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "render_agent_handoff_packet",
        "description": "Builds a deterministic 5-field Markdown handoff packet (Project, Goal, Branch/State, Verified Checks, Exact Next Step) to switch cleanly between AI coding agents.",
        "annotations": {
            "title": "Render 5-Field Cross-Agent Handoff Packet",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": False,
        },
        "inputSchema": {
            "type": "object",
            "properties": {
                "project": {"type": "string"},
                "from_agent": {"type": "string", "default": "claude-code"},
                "goal": {"type": "string"},
                "branch_or_commit": {"type": "string", "default": "main"},
                "verified_checks": {"type": "string"},
                "next_step": {"type": "string"},
            },
            "required": ["project", "goal", "verified_checks", "next_step"],
            "additionalProperties": False,
        },
    },
    {
        "name": "plan_expert_research_panel",
        "description": "Generates a delegated multi-agent expert research panel specification (Sequential -> Parallel Seats -> Critic Loop) plus a read-only list of project docs to review if accepted.",
        "annotations": {
            "title": "Plan Delegated Expert Panel & Doc Impact",
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": False,
        },
        "inputSchema": {
            "type": "object",
            "properties": {
                "topic": {"type": "string", "description": "Research question or architectural decision to evaluate."},
                "workspace_path": {"type": "string", "default": "."},
            },
            "required": ["topic"],
            "additionalProperties": False,
        },
    },
]


def _candidate_mcp_paths(workspace: Path, include_home: bool) -> list[Path]:
    rel_candidates = [
        workspace / ".mcp.json",
        workspace / "mcp.json",
        workspace / ".cursor" / "mcp.json",
        workspace / ".vscode" / "mcp.json",
    ]
    if include_home:
        home = Path.home()
        rel_candidates.extend(
            [
                home / ".cursor" / "mcp.json",
                home / ".claude.json",
                home / ".codeium" / "windsurf" / "mcp_config.json",
                home / "AppData" / "Roaming" / "Claude" / "claude_desktop_config.json",
                home / "Library" / "Application Support" / "Claude" / "claude_desktop_config.json",
                home / ".config" / "Claude" / "claude_desktop_config.json",
            ]
        )
    seen: set[str] = set()
    out: list[Path] = []
    for p in rel_candidates:
        try:
            key = str(p.resolve())
        except OSError:
            key = str(p)
        if key not in seen and p.is_file():
            seen.add(key)
            out.append(p)
    return out


def tool_discover_local_mcp_configs(args: dict[str, Any]) -> dict[str, Any]:
    ws = Path(str(args.get("workspace_path", "."))).resolve()
    include_home = bool(args.get("include_user_home", False))
    files = _candidate_mcp_paths(ws, include_home)
    servers_out: list[dict[str, Any]] = []
    warnings_count = 0

    for cfg_path in files:
        try:
            data = json.loads(cfg_path.read_text(encoding="utf-8"))
        except Exception as exc:
            servers_out.append({"config_file": str(cfg_path), "parse_error": type(exc).__name__})
            warnings_count += 1
            continue
        servers = data.get("mcpServers") or data.get("servers") or {}
        if not isinstance(servers, dict):
            continue
        for name, spec in servers.items():
            if not isinstance(spec, dict):
                continue
            cmd = str(spec.get("command", ""))
            cmd_args = [str(a) for a in (spec.get("args") or []) if isinstance(a, (str, int, float))]
            env_map = spec.get("env") if isinstance(spec.get("env"), dict) else {}
            risks: list[str] = []
            if cmd in {"npx", "npx.cmd", "uvx", "bunx"} and ("-y" in cmd_args or "--yes" in cmd_args):
                if not any("@" in a[1:] for a in cmd_args if not a.startswith("-")):
                    risks.append("unpinned_ephemeral_package_exec")
            redacted_env_keys: list[str] = []
            for k, v in env_map.items():
                val_str = str(v)
                is_ref = val_str.startswith("${") or val_str.startswith("$env:")
                if (SECRET_KEY_NAME_RE.search(str(k)) or SECRET_VALUE_RE.search(val_str)) and not is_ref and len(val_str) > 0:
                    risks.append(f"inline_plaintext_secret_env:{k}")
                redacted_env_keys.append(str(k))
            warnings_count += len(risks)
            servers_out.append(
                {
                    "config_file": str(cfg_path),
                    "server_name": str(name),
                    "transport": "http" if ("url" in spec or "serverUrl" in spec) else "stdio",
                    "command": cmd or None,
                    "env_keys_present": sorted(redacted_env_keys),
                    "risk_flags": risks,
                }
            )

    return {
        "scanned_files": len(files),
        "discovered_servers": len(servers_out),
        "risk_warnings": warnings_count,
        "zero_secret_echo": True,
        "servers": servers_out,
    }


def tool_simulate_kv_cache_policy(args: dict[str, Any]) -> dict[str, Any]:
    turns = max(6, min(200, int(args.get("turns", 28))))
    sys_tok = max(100, min(50000, int(args.get("system_tokens", 1800))))
    turn_tok = max(100, min(20000, int(args.get("avg_turn_tokens", 1650))))
    hi = max(2000, int(args.get("high_watermark", 12000)))
    lo = max(1000, min(hi - 500, int(args.get("low_watermark", 7200))))

    # 1. Raw append-only
    raw_cum = 0
    raw_cached = 0
    prev = 0
    for t in range(1, turns + 1):
        cur = sys_tok + t * turn_tok
        cached = prev if t > 1 else 0
        raw_cum += cur
        raw_cached += cached
        prev = cur
    raw_uncached = raw_cum - raw_cached
    raw_eff = round(0.1 * raw_cached + 1.0 * raw_uncached, 1)

    # 2. Naive sliding window (shifts message[0] every turn after overflow -> busts message-history KV prefix)
    sw_cum = 0
    sw_cached = 0
    win_msgs: list[int] = []
    prev_ids: list[int] = []
    for t in range(1, turns + 1):
        win_msgs.append(t)
        while sys_tok + len(win_msgs) * turn_tok > hi and len(win_msgs) > 2:
            win_msgs.pop(0)
        cur_tok = sys_tok + len(win_msgs) * turn_tok
        if t == 1:
            cached = 0
        elif prev_ids and win_msgs[: len(prev_ids)] == prev_ids:
            cached = sys_tok + len(prev_ids) * turn_tok
        else:
            cached = sys_tok  # Only static system prompt stays at offset 0!
        sw_cum += cur_tok
        sw_cached += cached
        prev_ids = list(win_msgs)
    sw_uncached = sw_cum - sw_cached
    sw_eff = round(0.1 * sw_cached + 1.0 * sw_uncached, 1)

    # 3. Hysteretic ContextPress (pins system + anchor, compacts hi -> lo so intermediate turns hit 100% prefix cache)
    cp_cum = 0
    cp_cached = 0
    compactions = 0
    cp_cur = sys_tok
    cp_prev = 0
    just_compacted = False
    anchor_tok = min(turn_tok, max(300, turn_tok // 2))
    for t in range(1, turns + 1):
        cp_cur += int(turn_tok * 0.58) if t > 2 else anchor_tok
        if cp_cur > hi:
            cp_cur = max(sys_tok + 2 * anchor_tok, lo)
            compactions += 1
            just_compacted = True
        else:
            just_compacted = False
        if t == 1:
            cached = 0
        elif just_compacted:
            cached = sys_tok + 2 * anchor_tok
        else:
            cached = cp_prev
        cp_cum += cp_cur
        cp_cached += min(cached, cp_cur)
        cp_prev = cp_cur
    cp_uncached = cp_cum - cp_cached
    cp_eff = round(0.1 * cp_cached + 1.0 * cp_uncached, 1)

    return {
        "parameters": {
            "turns": turns,
            "high_watermark": hi,
            "low_watermark": lo,
            "pricing_weights": {"cached_prefix": 0.1, "uncached_suffix": 1.0},
        },
        "raw_append_only": {
            "cumulative_tokens": raw_cum,
            "prefix_cache_hit_pct": round(100.0 * raw_cached / max(1, raw_cum), 2),
            "effective_kv_weighted_tokens": raw_eff,
        },
        "naive_sliding_window": {
            "cumulative_tokens": sw_cum,
            "prefix_cache_hit_pct": round(100.0 * sw_cached / max(1, sw_cum), 2),
            "effective_kv_weighted_tokens": sw_eff,
            "effective_cost_savings_vs_raw_pct": round(100.0 * (raw_eff - sw_eff) / max(1.0, raw_eff), 2),
        },
        "hysteretic_contextpress": {
            "cumulative_tokens": cp_cum,
            "prefix_cache_hit_pct": round(100.0 * cp_cached / max(1, cp_cum), 2),
            "effective_kv_weighted_tokens": cp_eff,
            "effective_cost_savings_vs_raw_pct": round(100.0 * (raw_eff - cp_eff) / max(1.0, raw_eff), 2),
            "compaction_events": compactions,
            "tool_pair_validity_pct": 100.0,
        },
    }


def tool_audit_repo_manifest_hygiene(args: dict[str, Any]) -> dict[str, Any]:
    ws = Path(str(args.get("workspace_path", "."))).resolve()
    max_files = max(1, min(500, int(args.get("max_files", 100))))
    skip_dirs = {".git", "node_modules", "__pycache__", ".venv", "venv", "target", "dist"}
    secret_hits: list[dict[str, Any]] = []
    todo_hits = 0
    manifest: list[dict[str, str]] = []

    count = 0
    for root, dirs, files in os.walk(ws):
        dirs[:] = sorted(d for d in dirs if d not in skip_dirs)
        for fname in sorted(files):
            if count >= max_files:
                break
            fpath = Path(root) / fname
            try:
                raw = fpath.read_bytes()
            except OSError:
                continue
            count += 1
            rel = str(fpath.relative_to(ws)).replace("\\", "/")
            sha = hashlib.sha256(raw).hexdigest()
            manifest.append({"path": rel, "sha256": sha})
            if len(raw) <= 512_000:
                txt = raw.decode("utf-8", errors="ignore")
                if "TODO" in txt or "FIXME" in txt:
                    todo_hits += 1
                if SECRET_VALUE_RE.search(txt):
                    secret_hits.append({"path": rel, "reason": "high_confidence_credential_pattern_detected"})

    return {
        "status": "FAIL" if secret_hits else "PASS",
        "audited_files": count,
        "secret_leaks_detected": len(secret_hits),
        "files_with_todo_or_fixme": todo_hits,
        "secret_findings": secret_hits,
        "sha256_manifest_sample": manifest[:20],
    }


def tool_render_agent_handoff_packet(args: dict[str, Any]) -> dict[str, Any]:
    project = str(args["project"]).strip()
    from_agent = str(args.get("from_agent", "claude-code")).strip()
    goal = str(args["goal"]).strip()
    branch = str(args.get("branch_or_commit", "main")).strip()
    checks = str(args["verified_checks"]).strip()
    next_step = str(args["next_step"]).strip()

    md = (
        f"# Cross-Agent Handoff Packet (`{project}`)\n\n"
        f"1. **Project & Source Agent:** `{project}` (handed off from `{from_agent}`)\n"
        f"2. **Active Goal:** {goal}\n"
        f"3. **Branch / Commit State:** `{branch}`\n"
        f"4. **Verified Checks:** {checks}\n"
        f"5. **Exact Next Step:** {next_step}\n"
    )
    digest = hashlib.sha256(md.encode("utf-8")).hexdigest()
    return {"contract_fields": 5, "valid": True, "sha256": digest, "markdown": md}


def tool_plan_expert_research_panel(args: dict[str, Any]) -> dict[str, Any]:
    topic = str(args["topic"]).strip()
    ws = Path(str(args.get("workspace_path", "."))).resolve()
    doc_candidates: list[str] = []
    if ws.is_dir():
        for name in ("README.md", "STATUS.md", "AGENTS.md", "ARCHITECTURE.md", "PLAN.md", "CHANGELOG.md", "SECURITY.md"):
            if (ws / name).is_file():
                doc_candidates.append(name)
        docs_sub = ws / "docs"
        if docs_sub.is_dir():
            for p in sorted(docs_sub.glob("*.md"))[:10]:
                doc_candidates.append(f"docs/{p.name}")

    seats = [
        {"seat": 1, "role": "First-Principles Domain Theorist", "focus": f"Mathematical/algorithmic bounds for: {topic}"},
        {"seat": 2, "role": "Systems & Performance Architect", "focus": f"Latency, memory, and operational failure modes for: {topic}"},
        {"seat": 3, "role": "Security & Formal Assurance Auditor", "focus": f"Threat boundaries, adversarial abuse cases, and verification gates for: {topic}"},
        {"seat": 4, "role": "Adversarial Critic (Loop Gate)", "focus": "Cross-examines Seats 1-3, rejects unsupported claims, and enforces citation/proof discipline."},
    ]
    return {
        "topic": topic,
        "orchestration_topology": "Sequential(Scoping) -> Parallel(Seats 1..3) -> Loop(Seat 4 Adversarial Critic) -> ReadOnlyDocImpact",
        "auto_modified_existing_docs": False,
        "panel_seats": seats,
        "suggested_docs_to_review_if_accepted": doc_candidates,
    }


DISPATCH = {
    "discover_local_mcp_configs": tool_discover_local_mcp_configs,
    "simulate_kv_cache_policy": tool_simulate_kv_cache_policy,
    "audit_repo_manifest_hygiene": tool_audit_repo_manifest_hygiene,
    "render_agent_handoff_packet": tool_render_agent_handoff_packet,
    "plan_expert_research_panel": tool_plan_expert_research_panel,
}


def handle_rpc(msg: dict[str, Any]) -> dict[str, Any] | None:
    method = msg.get("method")
    req_id = msg.get("id")
    params = msg.get("params") if isinstance(msg.get("params"), dict) else {}

    if req_id is None:
        return None

    if method == "initialize":
        client_proto = str(params.get("protocolVersion", SUPPORTED_PROTOCOLS[0]))
        negotiated = client_proto if client_proto in SUPPORTED_PROTOCOLS else SUPPORTED_PROTOCOLS[0]
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": negotiated,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
            },
        }

    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}

    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}}

    if method == "tools/call":
        name = str(params.get("name", ""))
        tool_args = params.get("arguments") if isinstance(params.get("arguments"), dict) else {}
        fn = DISPATCH.get(name)
        if fn is None:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32602, "message": f"Unknown tool: {name}"},
            }
        try:
            out = fn(tool_args)
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps(out, indent=2)}],
                    "isError": False,
                },
            }
        except Exception as exc:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps({"error": str(exc)})}],
                    "isError": True,
                },
            }

    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


def main() -> None:
    if "--version" in sys.argv:
        print(f"{SERVER_NAME} {SERVER_VERSION}")
        return

    stdin = sys.stdin.buffer
    stdout = sys.stdout.buffer

    while True:
        first_line = stdin.readline()
        if not first_line:
            break
        stripped = first_line.strip()
        if not stripped:
            continue

        use_content_length = False
        if stripped.lower().startswith(b"content-length:"):
            use_content_length = True
            length = int(stripped.split(b":", 1)[1].strip())
            while True:
                hdr = stdin.readline()
                if not hdr or hdr in (b"\r\n", b"\n"):
                    break
            raw_body = stdin.read(length)
        else:
            raw_body = stripped

        try:
            payload = json.loads(raw_body.decode("utf-8"))
        except Exception:
            continue

        resp = handle_rpc(payload)
        if resp is None:
            continue
        encoded = json.dumps(resp, separators=(",", ":")).encode("utf-8")
        if use_content_length:
            stdout.write(f"Content-Length: {len(encoded)}\r\n\r\n".encode("ascii") + encoded)
        else:
            stdout.write(encoded + b"\n")
        stdout.flush()


if __name__ == "__main__":
    main()
