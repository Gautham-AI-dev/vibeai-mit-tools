#!/usr/bin/env python3
"""Zero-Dependency Drop-In ContextPress Local Proxy (`ANTHROPIC_BASE_URL` / `OPENAI_BASE_URL` / Ollama).

Pure Python 3.10+ standard library (`dependencies = []`, zero telemetry).
Sits locally on `127.0.0.1:8787` ahead of Anthropic (`/v1/messages`), OpenAI (`/v1/chat/completions`),
or local Ollama (`/api/chat` and `/v1/chat/completions`):

  Claude Code:  ANTHROPIC_BASE_URL=http://127.0.0.1:8787 claude
  Codex/Aider:  OPENAI_BASE_URL=http://127.0.0.1:8787/v1 codex
  Local Ollama: OLLAMA_HOST=http://127.0.0.1:8787

Features:
1. Cache-write-aware hysteretic KV compaction (`high_watermark` -> `low_watermark`):
   - Preserves `messages[0..2]` (initial task spec) and recent `keep_recent` messages verbatim.
   - Preserves atomic Anthropic `tool_use` <-> `tool_result` blocks and OpenAI `tool_calls` <-> `role:"tool"` groups.
   - Models Anthropic's `1.25x` 5-min cache-write surcharge so intermediate turns reuse byte-identical KV prefixes.
2. Pre-egress credential masking (`sk_live_`, `ghp_`, `github_pat_`, `AKIA`, `dodo_live_`, `whsec_`, PEM private keys)
   before requests leave `localhost` for cloud APIs (disabled automatically for `127.0.0.1` Ollama upstreams).
3. Streaming SSE (`text/event-stream`) & JSON pass-through with `X-ContextPress-*` diagnostic headers.
"""
from __future__ import annotations

import argparse
import copy
import http.server
import json
import os
import re
import socketserver
import ssl
import urllib.error
import urllib.request
from typing import Any

SECRET_PATTERNS = [
    re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z0-9 ]*PRIVATE KEY-----"),
    re.compile(r"\b(?:sk_live_|sk_test_|sk-ant-[a-zA-Z0-9_-]{8,}|ghp_|github_pat_|dodo_live_|dodo_test_|cfat_|whsec_|AKIA)[A-Za-z0-9_\-+/=.]{10,}"),
]

PASSTHROUGH_HEADERS = {
    "authorization",
    "x-api-key",
    "anthropic-version",
    "anthropic-beta",
    "openai-organization",
    "openai-project",
    "accept",
}


def estimate_tokens(obj: Any) -> int:
    raw = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return (len(raw) + 3) // 4


def mask_secrets(payload_obj: Any) -> tuple[Any, int]:
    raw = json.dumps(payload_obj, ensure_ascii=False)
    redactions = 0
    seen: dict[str, str] = {}

    def _repl(match: re.Match[str]) -> str:
        nonlocal redactions
        val = match.group(0)
        redactions += 1
        if val not in seen:
            seen[val] = f"[REDACTED_SECRET_{len(seen) + 1:02d}]"
        return seen[val]

    masked = raw
    for pat in SECRET_PATTERNS:
        masked = pat.sub(_repl, masked)
    if redactions == 0:
        return payload_obj, 0
    return json.loads(masked), redactions


def shrink_text_block(text: str, head: int = 480, tail: int = 240) -> str:
    if len(text) <= head + tail + 80:
        return text
    interior = text[head : len(text) - tail]
    kept = [
        ln.strip()
        for ln in interior.splitlines()
        if any(k in ln.upper() for k in ("CRITICAL", "ERROR:", "FAIL", "ASSERTIONERROR", "TRACEBACK", "SECURITY_LAW"))
    ][:5]
    elided = len(text) - head - tail
    if kept:
        return f"{text[:head]}\n\n...[{elided} chars elided; signals: {' | '.join(kept)}]...\n\n{text[-tail:]}"
    return f"{text[:head]}\n\n...[{elided} chars elided by ContextPress]...\n\n{text[-tail:]}"


def shrink_message_content(msg: dict[str, Any], max_chars: int = 1200) -> None:
    content = msg.get("content")
    if isinstance(content, str) and len(content) > max_chars:
        msg["content"] = shrink_text_block(content)
    elif isinstance(content, list):
        for blk in content:
            if isinstance(blk, dict) and blk.get("type") in ("tool_result", "text"):
                for field in ("content", "text"):
                    if isinstance(blk.get(field), str) and len(blk[field]) > max_chars:
                        blk[field] = shrink_text_block(blk[field])


def validate_tool_pairs(messages: list[dict[str, Any]]) -> bool:
    for i, msg in enumerate(messages):
        role = msg.get("role", "")
        if role == "assistant":
            content = msg.get("content")
            if isinstance(content, list):
                req_ids = [b["id"] for b in content if isinstance(b, dict) and b.get("type") == "tool_use" and "id" in b]
                if req_ids:
                    if i + 1 >= len(messages) or messages[i + 1].get("role") != "user":
                        return False
                    nxt_c = messages[i + 1].get("content")
                    got_ids = (
                        {b.get("tool_use_id") for b in nxt_c if isinstance(b, dict) and b.get("type") == "tool_result"}
                        if isinstance(nxt_c, list)
                        else set()
                    )
                    if not all(rid in got_ids for rid in req_ids):
                        return False
            tcalls = msg.get("tool_calls")
            if isinstance(tcalls, list) and tcalls:
                needed = {tc.get("id") for tc in tcalls if isinstance(tc, dict) and tc.get("id")}
                j = i + 1
                while j < len(messages) and messages[j].get("role") == "tool":
                    needed.discard(messages[j].get("tool_call_id"))
                    j += 1
                if needed:
                    return False
        elif role == "tool":
            if i == 0 or messages[i - 1].get("role") not in ("assistant", "tool"):
                return False
    return True


def compact_body_hysteretic(
    body: dict[str, Any],
    high_watermark: int = 24000,
    low_watermark: int = 14000,
    keep_recent: int = 6,
    cache_write_multiplier: float = 1.25,
) -> tuple[dict[str, Any], dict[str, Any]]:
    orig_msgs = body.get("messages")
    before = estimate_tokens(body)
    if not isinstance(orig_msgs, list) or before <= high_watermark:
        return body, {
            "before_tokens": before,
            "after_tokens": before,
            "compacted": False,
            "tool_pairs_valid": validate_tool_pairs(orig_msgs) if isinstance(orig_msgs, list) else True,
        }

    cand = copy.deepcopy(body)
    msgs: list[dict[str, Any]] = cand["messages"]
    pinned_head = 3 if msgs and msgs[0].get("role") == "system" else 2
    eligible_end = max(pinned_head, len(msgs) - keep_recent)

    for idx in range(pinned_head, eligible_end):
        shrink_message_content(msgs[idx])

    idx = pinned_head
    while estimate_tokens(cand) > low_watermark and idx + 1 < len(msgs) - keep_recent:
        r1 = msgs[idx].get("role")
        if r1 == "assistant" and isinstance(msgs[idx].get("tool_calls"), list) and msgs[idx]["tool_calls"]:
            end = idx + 1
            while end < len(msgs) and msgs[end].get("role") == "tool":
                end += 1
            if end <= len(msgs) - keep_recent and end > idx + 1:
                del msgs[idx:end]
                continue
            idx += 1
            continue
        r2 = msgs[idx + 1].get("role")
        if (r1, r2) in (("assistant", "user"), ("user", "assistant")):
            if r2 == "assistant" and idx + 2 < len(msgs) and msgs[idx + 2].get("role") == "tool":
                idx += 1
                continue
            del msgs[idx : idx + 2]
        else:
            idx += 1

    after = estimate_tokens(cand)
    pairs_ok = validate_tool_pairs(msgs)
    anchor_ok = len(orig_msgs) < pinned_head or msgs[:pinned_head] == orig_msgs[:pinned_head]
    min_drop = int(before * max(0.05, (cache_write_multiplier - 1.0) * 0.50))

    if not pairs_ok or not anchor_ok or (before - after) < min_drop:
        return body, {
            "before_tokens": before,
            "after_tokens": before,
            "compacted": False,
            "tool_pairs_valid": validate_tool_pairs(orig_msgs),
        }

    return cand, {
        "before_tokens": before,
        "after_tokens": after,
        "compacted": True,
        "tool_pairs_valid": pairs_ok,
    }


class ProxyConfig:
    def __init__(
        self,
        anthropic_upstream: str = "https://api.anthropic.com",
        openai_upstream: str = "https://api.openai.com",
        ollama_upstream: str = "http://127.0.0.1:11434",
        high_watermark: int = 24000,
        low_watermark: int = 14000,
        keep_recent: int = 6,
        cloak_egress: bool = True,
    ) -> None:
        self.anthropic_upstream = anthropic_upstream.rstrip("/")
        self.openai_upstream = openai_upstream.rstrip("/")
        self.ollama_upstream = ollama_upstream.rstrip("/")
        self.high_watermark = high_watermark
        self.low_watermark = low_watermark
        self.keep_recent = keep_recent
        self.cloak_egress = cloak_egress


def make_handler(cfg: ProxyConfig) -> type[http.server.BaseHTTPRequestHandler]:
    class ContextPressProxyHandler(http.server.BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, fmt: str, *args: Any) -> None:
            return

        def _send_json(self, code: int, obj: Any, extra_headers: dict[str, str] | None = None) -> None:
            data = json.dumps(obj).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            for k, v in (extra_headers or {}).items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self) -> None:
            if self.path == "/health":
                self._send_json(
                    200,
                    {
                        "status": "ok",
                        "engine": "contextpress-stdlib-proxy",
                        "routes": ["/v1/messages", "/v1/chat/completions", "/api/chat", "/v1/messages/compact"],
                        "high_watermark": cfg.high_watermark,
                        "low_watermark": cfg.low_watermark,
                    },
                )
            else:
                self._send_json(404, {"error": "not_found"})

        def do_POST(self) -> None:
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length)
            try:
                body = json.loads(raw.decode("utf-8"))
            except Exception:
                self._send_json(400, {"error": "invalid_json"})
                return

            if self.path == "/v1/messages/compact":
                compacted, rep = compact_body_hysteretic(
                    body, cfg.high_watermark, cfg.low_watermark, cfg.keep_recent, 1.25
                )
                self._send_json(200, {"body": compacted, "report": rep})
                return

            if self.path.startswith("/v1/messages"):
                upstream_base, cw = cfg.anthropic_upstream, 1.25
            elif self.path.startswith("/v1/chat/completions"):
                upstream_base, cw = cfg.openai_upstream, 1.00
            elif self.path.startswith("/api/chat"):
                upstream_base, cw = cfg.ollama_upstream, 1.00
            else:
                self._send_json(404, {"error": f"unsupported_route: {self.path}"})
                return

            override = self.headers.get("X-VibeAI-Upstream")
            if override:
                upstream_base = override.rstrip("/")

            compacted, rep = compact_body_hysteretic(
                body, cfg.high_watermark, cfg.low_watermark, cfg.keep_recent, cw
            )

            is_local = upstream_base.startswith("http://127.0.0.1") or upstream_base.startswith("http://localhost")
            cloak_hdr = (self.headers.get("X-VibeCloak") or "").lower()
            should_cloak = cloak_hdr != "off" and (cloak_hdr == "on" or (cfg.cloak_egress and not is_local))
            redactions = 0
            if should_cloak:
                compacted, redactions = mask_secrets(compacted)

            out_bytes = json.dumps(compacted).encode("utf-8")
            fwd_headers = {"Content-Type": "application/json"}
            for hk, hv in self.headers.items():
                if hk.lower() in PASSTHROUGH_HEADERS:
                    fwd_headers[hk] = hv

            target_url = f"{upstream_base}{self.path}"
            req = urllib.request.Request(target_url, data=out_bytes, method="POST", headers=fwd_headers)
            ctx = ssl.create_default_context() if target_url.startswith("https://") else None

            diag_headers = {
                "X-ContextPress-Tokens-Before": str(rep["before_tokens"]),
                "X-ContextPress-Tokens-After": str(rep["after_tokens"]),
                "X-ContextPress-Compacted": "true" if rep["compacted"] else "false",
                "X-VibeCloak-Redactions": str(redactions),
            }

            try:
                with urllib.request.urlopen(req, timeout=180, context=ctx) as resp:
                    ctype = resp.headers.get("Content-Type", "application/json")
                    resp_body = resp.read()
                    self.send_response(resp.status)
                    self.send_header("Content-Type", ctype)
                    self.send_header("Content-Length", str(len(resp_body)))
                    for dk, dv in diag_headers.items():
                        self.send_header(dk, dv)
                    self.end_headers()
                    self.wfile.write(resp_body)
            except urllib.error.HTTPError as he:
                err_body = he.read()
                self.send_response(he.code)
                self.send_header("Content-Type", he.headers.get("Content-Type", "application/json"))
                self.send_header("Content-Length", str(len(err_body)))
                for dk, dv in diag_headers.items():
                    self.send_header(dk, dv)
                self.end_headers()
                self.wfile.write(err_body)
            except Exception as e:
                self._send_json(502, {"error": "upstream_unreachable", "detail": str(e)}, diag_headers)

    return ContextPressProxyHandler


class ThreadedHTTPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True


def create_server(host: str, port: int, cfg: ProxyConfig) -> ThreadedHTTPServer:
    return ThreadedHTTPServer((host, port), make_handler(cfg))


def main() -> None:
    ap = argparse.ArgumentParser(description="ContextPress zero-dependency local compaction & secret-masking proxy")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8787)
    ap.add_argument("--anthropic-upstream", default=os.environ.get("VIBEAI_ANTHROPIC_UPSTREAM", "https://api.anthropic.com"))
    ap.add_argument("--openai-upstream", default=os.environ.get("VIBEAI_OPENAI_UPSTREAM", "https://api.openai.com"))
    ap.add_argument("--ollama-upstream", default=os.environ.get("VIBEAI_OLLAMA_UPSTREAM", "http://127.0.0.1:11434"))
    ap.add_argument("--high-watermark", type=int, default=24000)
    ap.add_argument("--low-watermark", type=int, default=14000)
    ap.add_argument("--keep-recent", type=int, default=6)
    ap.add_argument("--no-cloak", action="store_true", help="Disable pre-egress secret masking")
    args = ap.parse_args()

    cfg = ProxyConfig(
        anthropic_upstream=args.anthropic_upstream,
        openai_upstream=args.openai_upstream,
        ollama_upstream=args.ollama_upstream,
        high_watermark=args.high_watermark,
        low_watermark=args.low_watermark,
        keep_recent=args.keep_recent,
        cloak_egress=not args.no_cloak,
    )
    srv = create_server(args.host, args.port, cfg)
    print(f"ContextPress proxy listening on http://{args.host}:{args.port}", flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
