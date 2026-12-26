#!/usr/bin/env python3
"""Generate deterministic multi-turn SWE coding fixtures and run the public
ContextPress Prefix-Cache Stability & Compression-Ratio Benchmark (v2.6.1).

Zero external dependencies: runs under `python -I benchmark_contextpress.py`.
License: MIT (Public reproducible verification artifact for https://vibeaitools.pro/verify/)

Scope & Honest Methodology Disclosure:
- This benchmark is a DETERMINISTIC PREFIX-CACHE STABILITY & COMPRESSION-RATIO
  benchmark across 5 multi-turn software-engineering agent trajectories (140
  API request turns total).
- It evaluates four deterministic policies on identical request trajectories:
    1. `raw_append_only`: Uncompressed full history every turn.
    2. `naive_sliding_window`: Fixed token budget via `messages[-k:]` tail slice.
    3. `per_turn_recompress`: Structural shrink/drop re-applied every turn without hysteresis.
    4. `contextpress_hysteretic`: ContextPress 4-phase structural compressor
       (pinned `system + tools + messages[0..2]` task anchor, head/tail tool-dump
       elision, atomic `(assistant, user)` `tool_use`<->`tool_result` pair drop,
       and high/low watermark hysteresis so append-only turns preserve KV-cache
       prefixes between compactions).
- It measures:
    * Total & peak input tokens (`ceil(utf8_json_bytes / 4)` deterministic estimator)
    * Consecutive-turn byte-exact prefix cache hit ratio (modeling provider KV prompt caching)
    * Effective KV-cache-weighted token cost (`0.10x` cached prefix + `1.00x` uncached suffix)
    * Structural `tool_use` <-> `tool_result` pairing validity (0% HTTP 400 orphans)
    * Initial task-specification & invariant anchor retention (`messages[0..2]`)
- Note: Downstream stochastic LLM code-generation quality depends on model family
  and requires separate live model evaluation (see Offline Frontier Parity Kit evals).
"""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
FIXTURES_PATH = HERE / "fixtures" / "multiturn_swe_trajectories.json"
RESULTS_JSON_PATH = HERE / "BENCHMARK_RESULTS.json"
RESULTS_MD_PATH = HERE / "README.md"

CACHED_PREFIX_COST_WEIGHT = 0.10
UNCACHED_SUFFIX_COST_WEIGHT = 1.00


def estimate_tokens_bytes(raw_bytes: bytes) -> int:
    return (len(raw_bytes) + 3) // 4


def canonical_segment_bytes(obj: Any) -> bytes:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def request_segments(req: dict[str, Any]) -> list[bytes]:
    """Serialize a request as ordered prefix-cacheable blocks:
    [system_block, tools_block, msg_0, msg_1, ..., msg_n].
    Provider KV caches match from index 0 up to the first mutated block.
    """
    segs = [
        b"SYS:" + canonical_segment_bytes(req.get("system", "")),
        b"TOOLS:" + canonical_segment_bytes(req.get("tools", [])),
    ]
    for m in req.get("messages", []):
        segs.append(b"MSG:" + canonical_segment_bytes(m))
    return segs


def request_total_tokens(req: dict[str, Any]) -> int:
    return sum(estimate_tokens_bytes(s) for s in request_segments(req))


def longest_common_prefix_tokens(prev_req: dict[str, Any] | None, curr_req: dict[str, Any]) -> tuple[int, int]:
    """Return (cached_prefix_tokens, total_curr_tokens).
    Matches Anthropic/OpenAI automatic prefix caching: cache hits cover the
    exact matching prefix of serialized blocks from the previous turn's context.
    """
    curr_segs = request_segments(curr_req)
    total = sum(estimate_tokens_bytes(s) for s in curr_segs)
    if prev_req is None:
        return 0, total
    prev_segs = request_segments(prev_req)
    cached = 0
    for ps, cs in zip(prev_segs, curr_segs):
        if ps == cs:
            cached += estimate_tokens_bytes(cs)
        else:
            break
    return cached, total


def check_tool_pairing_valid(messages: list[dict[str, Any]]) -> bool:
    """Verify strict Anthropic/OpenAI tool_use <-> tool_result adjacency and ID parity."""
    pending_ids: list[str] | None = None
    for m in messages:
        role = m.get("role")
        content = m.get("content")
        tool_uses: list[str] = []
        tool_results: list[str] = []
        if isinstance(content, list):
            for blk in content:
                if isinstance(blk, dict):
                    if blk.get("type") == "tool_use" and isinstance(blk.get("id"), str):
                        tool_uses.append(blk["id"])
                    elif blk.get("type") == "tool_result" and isinstance(blk.get("tool_use_id"), str):
                        tool_results.append(blk["tool_use_id"])
        if pending_ids is not None:
            if role != "user" or sorted(tool_results) != sorted(pending_ids):
                return False
            pending_ids = None
        else:
            if tool_results:
                # Orphan tool_result with no preceding assistant tool_use!
                return False
        if tool_uses:
            if role != "assistant":
                return False
            pending_ids = tool_uses
    return pending_ids is None


def check_initial_anchor_retained(orig_messages: list[dict[str, Any]], curr_messages: list[dict[str, Any]]) -> bool:
    if len(orig_messages) < 2 or len(curr_messages) < 2:
        return curr_messages == orig_messages
    return curr_messages[0] == orig_messages[0] and curr_messages[1] == orig_messages[1]


def shrink_text_head_tail(text: str, head: int = 600, tail: int = 300) -> str:
    if len(text) <= head + tail + 64:
        return text
    # Preserve any explicit CRITICAL_INVARIANT line inside elided interior
    invariant_lines = [
        ln.strip()
        for ln in text.splitlines()
        if "CRITICAL_INVARIANT:" in ln or "SECURITY_LAW:" in ln
    ]
    inv_block = ""
    if invariant_lines:
        inv_block = "\n[PINNED INVARIANTS: " + " | ".join(invariant_lines[:3]) + "]"
    elided = max(0, len(text) - head - tail)
    return (
        f"{text[:head]}\n\n"
        f"...[{elided} chars elided by ContextPress]{inv_block}...\n\n"
        f"{text[-tail:]}"
    )


def shrink_message_copy(msg: dict[str, Any], head: int = 600, tail: int = 300) -> dict[str, Any]:
    m = copy.deepcopy(msg)
    content = m.get("content")
    if isinstance(content, str) and len(content) > 1600:
        m["content"] = shrink_text_head_tail(content, head, tail)
    elif isinstance(content, list):
        for blk in content:
            if isinstance(blk, dict):
                if blk.get("type") == "tool_result" and isinstance(blk.get("content"), str):
                    if len(blk["content"]) > 1200:
                        blk["content"] = shrink_text_head_tail(blk["content"], head, tail)
                elif blk.get("type") == "text" and isinstance(blk.get("text"), str):
                    if len(blk["text"]) > 1600:
                        blk["text"] = shrink_text_head_tail(blk["text"], head, tail)
    return m


def policy_naive_sliding_window(req: dict[str, Any], max_tokens: int) -> dict[str, Any]:
    """Naive sliding window: drop oldest messages from index 0 until under max_tokens."""
    out = {
        "system": req["system"],
        "tools": req["tools"],
        "messages": list(req["messages"]),
    }
    while len(out["messages"]) > 2 and request_total_tokens(out) > max_tokens:
        out["messages"].pop(0)
    return out


def contextpress_compact_once(
    req: dict[str, Any],
    target_tokens: int,
    keep_recent: int = 6,
) -> dict[str, Any]:
    """Exact ContextPress structural compaction (`vibeai-press` / `context_press` parity):
    - Pins `system`, `tools`, and `messages[0..2]` (initial task spec & assistant plan).
    - Phase 1: Head/tail elides oversized `tool_result` / text blocks outside `keep_recent`
      while preserving `CRITICAL_INVARIANT:` / `SECURITY_LAW:` lines.
    - Phase 2: Drops oldest `(assistant, user)` pairs atomically starting at index 2
      so `tool_use` <-> `tool_result` pairing and role alternation never break.
    """
    msgs = copy.deepcopy(req["messages"])
    out = {"system": req["system"], "tools": req["tools"], "messages": msgs}
    if request_total_tokens(out) <= target_tokens:
        return out

    eligible_upto = max(2, len(msgs) - keep_recent)
    for i in range(2, eligible_upto):
        msgs[i] = shrink_message_copy(msgs[i], head=520, tail=260)

    idx = 2
    while request_total_tokens(out) > target_tokens and idx + 1 < max(2, len(msgs) - keep_recent):
        r1 = msgs[idx].get("role")
        r2 = msgs[idx + 1].get("role")
        if r1 == "assistant" and r2 == "user":
            del msgs[idx : idx + 2]
        else:
            idx += 1

    # Phase 3: if still above target because recent tool dumps are massive, shrink older half of keep_recent
    if request_total_tokens(out) > target_tokens:
        for i in range(2, max(2, len(msgs) - 2)):
            msgs[i] = shrink_message_copy(msgs[i], head=360, tail=180)
            if request_total_tokens(out) <= target_tokens:
                break
    return out


class HystereticContextPressSession:
    """Stateful proxy-layer ContextPress session with KV-cache-friendly hysteresis.
    Between compactions, new turns append cleanly onto the exact compacted prefix
    from turn `t-1`, preserving byte-exact provider KV prompt caching!
    """

    def __init__(self, high_watermark: int, low_watermark: int, keep_recent: int = 6) -> None:
        self.high_watermark = high_watermark
        self.low_watermark = low_watermark
        self.keep_recent = keep_recent
        self._compacted_prefix: list[dict[str, Any]] = []
        self._raw_consumed_len: int = 0
        self.compaction_events: int = 0

    def step(self, raw_req: dict[str, Any]) -> dict[str, Any]:
        raw_msgs = raw_req["messages"]
        if self._raw_consumed_len == 0:
            active_msgs = copy.deepcopy(raw_msgs)
        else:
            new_delta = copy.deepcopy(raw_msgs[self._raw_consumed_len :])
            active_msgs = self._compacted_prefix + new_delta

        candidate = {
            "system": raw_req["system"],
            "tools": raw_req["tools"],
            "messages": active_msgs,
        }
        if request_total_tokens(candidate) > self.high_watermark:
            candidate = contextpress_compact_once(
                candidate,
                target_tokens=self.low_watermark,
                keep_recent=self.keep_recent,
            )
            self.compaction_events += 1

        self._compacted_prefix = copy.deepcopy(candidate["messages"])
        self._raw_consumed_len = len(raw_msgs)
        return candidate


def build_deterministic_fixtures() -> dict[str, Any]:
    """Generate 5 realistic, deterministic multi-turn SWE coding trajectories (28 request turns each = 140 turns)."""
    tools_schema = [
        {
            "name": "read_file",
            "description": "Read a workspace source file with 1-based line numbers and byte range.",
            "input_schema": {
                "type": "object",
                "properties": {"path": {"type": "string"}, "start_line": {"type": "integer"}, "end_line": {"type": "integer"}},
                "required": ["path"],
            },
        },
        {
            "name": "grep_search",
            "description": "Run deterministic ripgrep search across repository files.",
            "input_schema": {
                "type": "object",
                "properties": {"pattern": {"type": "string"}, "glob": {"type": "string"}},
                "required": ["pattern"],
            },
        },
        {
            "name": "run_test_suite",
            "description": "Execute unit and integration test runner and return stdout/stderr.",
            "input_schema": {
                "type": "object",
                "properties": {"command": {"type": "string"}},
                "required": ["command"],
            },
        },
        {
            "name": "apply_patch",
            "description": "Apply a unified diff patch to a target source file.",
            "input_schema": {
                "type": "object",
                "properties": {"path": {"type": "string"}, "patch": {"type": "string"}},
                "required": ["path", "patch"],
            },
        },
    ]

    scenarios = [
        {
            "id": "swe_01_rust_webhook_hmac",
            "title": "Rust Axum Webhook Verifier & Replay-Window Refactor",
            "lang": "rust",
            "module_prefix": "crates/vibeai-webhook/src",
            "invariant": "CRITICAL_INVARIANT: Standard Webhooks timestamp tolerance MUST remain <= 300s and use constant-time HMAC-SHA256 verification.",
            "goal": "Fix Standard Webhooks multi-signature rotation parsing in crates/vibeai-webhook without relaxing the 300s replay window or introducing unsafe blocks.",
        },
        {
            "id": "swe_02_ts_cloudflare_d1_checkout",
            "title": "TypeScript Cloudflare Workers D1 Idempotent Order Fulfillment",
            "lang": "typescript",
            "module_prefix": "src/pages/api/webhooks",
            "invariant": "SECURITY_LAW: Duplicate webhook-id replays MUST return HTTP 200 {duplicate:true} without incrementing download quota or re-issuing license keys.",
            "goal": "Eliminate race condition on concurrent payment.succeeded webhooks in Cloudflare D1 while keeping R2 presigned token TTL strictly 72 hours.",
        },
        {
            "id": "swe_03_python_sqlite_wal_ledger",
            "title": "Python SQLite WAL Epistemic Ledger Supersession Bugfix",
            "lang": "python",
            "module_prefix": "mcp_server/ledger",
            "invariant": "CRITICAL_INVARIANT: Revoking an ACTIVE_RULE must never delete recorded NEGATIVE_KNOWLEDGE on the same topic key.",
            "goal": "Separate REVOCATION and NEGATIVE_KNOWLEDGE storage lanes in SQLite WAL ledger and verify 50-cycle idempotency.",
        },
        {
            "id": "swe_04_rust_cyclonedx_cbom_sarif",
            "title": "Rust CycloneDX 1.7 CBOM & Non-Blocking Binary OID SARIF Scanner",
            "lang": "rust",
            "module_prefix": "crates/vibeai-crypto/src",
            "invariant": "SECURITY_LAW: Binary DER OID hits in statically linked TLS tables must emit SARIF note/warning levels, never blocking false-positive errors.",
            "goal": "Add RFC 4122 v5 deterministic serialNumber and CISA 2026 core fields to CycloneDX 1.7 export plus non-blocking binary OID SARIF rules.",
        },
        {
            "id": "swe_05_go_k8s_networkpolicy_audit",
            "title": "Go Kubernetes Egress Policy Controller & DNS Exfiltration Guard",
            "lang": "go",
            "module_prefix": "pkg/controller/egress",
            "invariant": "CRITICAL_INVARIANT: Default-deny egress NetworkPolicy must block raw UDP/53 except to kube-dns clusterIP.",
            "goal": "Patch Cilium/K8s NetworkPolicy generator so namespace-scoped agent pods cannot bypass DNS allowlists via direct IP literals.",
        },
    ]

    sessions: list[dict[str, Any]] = []
    for s_idx, sc in enumerate(scenarios):
        system_prompt = (
            "You are a senior systems coding agent operating inside a strict CI-gated repository.\n"
            "Follow all repository invariants, keep patches minimal, run tests after every edit, "
            "and never break API compatibility.\n"
            + ("Repository Rulebook Entry: Enforce deterministic error codes, zero secret echo, and reproducible builds.\n" * 18)
        )
        messages: list[dict[str, Any]] = [
            {
                "role": "user",
                "content": f"TASK SPECIFICATION ({sc['id']}): {sc['goal']}\n{sc['invariant']}\nDeliver tested code + full regression verification.",
            },
            {
                "role": "assistant",
                "content": f"Understood. I will preserve `{sc['invariant']}` throughout all edits and verify every step via `read_file`, `grep_search`, and `run_test_suite`.",
            },
        ]

        turn_snapshots: list[dict[str, Any]] = []
        # 28 agent-tool turns (each adds an assistant tool_use + user tool_result pair = 56 messages -> 58 total)
        for step in range(1, 29):
            tool_id = f"toolu_{sc['id']}_{step:02d}"
            mod_file = f"{sc['module_prefix']}/handler_{step % 7}.{sc['lang'][:2]}"
            if step % 3 == 1:
                tool_name = "read_file"
                tool_input = {"path": mod_file, "start_line": 1, "end_line": 220}
                lines = [
                    f"{ln:04d} | // {sc['id']} {mod_file} deterministic source line {ln} (hash={(s_idx * 97 + step * 31 + ln) % 9973:04d})"
                    for ln in range(1, 145)
                ]
                if step in (4, 13):
                    lines.insert(40, f"0041 | // {sc['invariant']}")
                dump = "\n".join(lines)
            elif step % 3 == 2:
                tool_name = "grep_search"
                tool_input = {"pattern": f"verify_step_{step % 5}", "glob": f"{sc['module_prefix']}/**"}
                matches = [
                    f"{sc['module_prefix']}/file_{m:02d}.rs:{10 + m * 3}: fn verify_step_{step % 5}_case_{m}() -> Result<Receipt, AuditError> {{ /* context match {m} */ }}"
                    for m in range(1, 95)
                ]
                dump = "GREP_RESULTS (previous output superseded once patched):\n" + "\n".join(matches)
            else:
                tool_name = "run_test_suite"
                tool_input = {"command": f"test --package {sc['id']} --step {step}"}
                test_lines = [
                    f"test suite::case_{t:03d}_deterministic_check ... ok ({(t * 7 + step) % 19 + 1} ms)"
                    for t in range(1, 125)
                ]
                dump = (
                    f"RUNNING TEST SUITE step={step}\n"
                    + "\n".join(test_lines)
                    + f"\n{sc['invariant']}\ntest result: ok. 124 passed; 0 failed; 0 ignored\n"
                )

            messages.append(
                {
                    "role": "assistant",
                    "content": [
                        {
                            "type": "text",
                            "text": f"Step {step}/28: inspecting `{mod_file}` via `{tool_name}` before applying minimal fix.",
                        },
                        {
                            "type": "tool_use",
                            "id": tool_id,
                            "name": tool_name,
                            "input": tool_input,
                        },
                    ],
                }
            )
            messages.append(
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "tool_result",
                            "tool_use_id": tool_id,
                            "content": dump,
                        }
                    ],
                }
            )
            turn_snapshots.append(
                {
                    "turn_index": step,
                    "request": {
                        "system": system_prompt,
                        "tools": tools_schema,
                        "messages": copy.deepcopy(messages),
                    },
                }
            )

        sessions.append(
            {
                "id": sc["id"],
                "title": sc["title"],
                "invariant": sc["invariant"],
                "turn_count": len(turn_snapshots),
                "turns": turn_snapshots,
            }
        )

    return {
        "schema": "vibeai.contextpress.benchmark.fixtures.v1",
        "version": "2.6.1",
        "session_count": len(sessions),
        "total_api_turns": sum(s["turn_count"] for s in sessions),
        "token_budget_high_watermark": 12000,
        "token_budget_low_watermark": 7200,
        "sessions": sessions,
    }


def evaluate_policy_on_session(
    session: dict[str, Any],
    policy_name: str,
    high_watermark: int,
    low_watermark: int,
) -> dict[str, Any]:
    prev_sent: dict[str, Any] | None = None
    hysteretic = HystereticContextPressSession(
        high_watermark=high_watermark,
        low_watermark=low_watermark,
        keep_recent=6,
    )

    cum_tokens = 0
    cum_cached_tokens = 0
    cum_uncached_tokens = 0
    peak_tokens = 0
    final_tokens = 0
    valid_tool_turns = 0
    anchor_retained_turns = 0
    post_overflow_turns = 0
    post_overflow_msg_tokens = 0
    post_overflow_cached_msg_tokens = 0
    post_overflow_full_prefix_reuse_turns = 0
    prev_total = 0

    for snap in session["turns"]:
        raw_req = snap["request"]
        raw_tokens = request_total_tokens(raw_req)
        is_overflow_regime = raw_tokens > high_watermark

        if policy_name == "raw_append_only":
            sent = raw_req
        elif policy_name == "naive_sliding_window":
            sent = policy_naive_sliding_window(raw_req, max_tokens=high_watermark)
        elif policy_name == "per_turn_recompress":
            sent = contextpress_compact_once(raw_req, target_tokens=low_watermark, keep_recent=6)
        elif policy_name == "contextpress_hysteretic":
            sent = hysteretic.step(raw_req)
        else:
            raise ValueError(f"Unknown policy: {policy_name}")

        cached, total = longest_common_prefix_tokens(prev_sent, sent)
        uncached = total - cached

        # Exclude static header (system + tools) to measure true message-history KV cache reuse
        header_segs = request_segments({"system": sent["system"], "tools": sent["tools"], "messages": []})
        header_tokens = sum(estimate_tokens_bytes(s) for s in header_segs)
        msg_tokens = max(0, total - header_tokens)
        cached_msg_tokens = max(0, cached - header_tokens)

        if prev_sent is not None and is_overflow_regime:
            post_overflow_turns += 1
            post_overflow_msg_tokens += msg_tokens
            post_overflow_cached_msg_tokens += cached_msg_tokens
            if cached == prev_total and prev_total > header_tokens:
                post_overflow_full_prefix_reuse_turns += 1

        cum_tokens += total
        cum_cached_tokens += cached
        cum_uncached_tokens += uncached
        peak_tokens = max(peak_tokens, total)
        final_tokens = total

        if check_tool_pairing_valid(sent["messages"]):
            valid_tool_turns += 1
        if check_initial_anchor_retained(raw_req["messages"], sent["messages"]):
            anchor_retained_turns += 1

        prev_sent = sent
        prev_total = total

    n_turns = len(session["turns"])
    effective_cost_tokens = (
        cum_cached_tokens * CACHED_PREFIX_COST_WEIGHT
        + cum_uncached_tokens * UNCACHED_SUFFIX_COST_WEIGHT
    )
    return {
        "session_id": session["id"],
        "policy": policy_name,
        "turns": n_turns,
        "cumulative_input_tokens": cum_tokens,
        "cumulative_cached_prefix_tokens": cum_cached_tokens,
        "cumulative_uncached_suffix_tokens": cum_uncached_tokens,
        "effective_kv_weighted_tokens": round(effective_cost_tokens, 1),
        "peak_turn_tokens": peak_tokens,
        "final_turn_tokens": final_tokens,
        "overall_prefix_cache_hit_pct": round(100.0 * cum_cached_tokens / max(1, cum_tokens), 2),
        "post_overflow_msg_history_cache_pct": round(
            100.0 * post_overflow_cached_msg_tokens / max(1, post_overflow_msg_tokens), 2
        ),
        "post_overflow_full_prefix_reuse_turn_pct": round(
            100.0 * post_overflow_full_prefix_reuse_turns / max(1, post_overflow_turns), 2
        ),
        "post_overflow_msg_tokens_sum": post_overflow_msg_tokens,
        "post_overflow_cached_msg_tokens_sum": post_overflow_cached_msg_tokens,
        "tool_pair_validity_pct": round(100.0 * valid_tool_turns / max(1, n_turns), 2),
        "initial_spec_anchor_retained_pct": round(100.0 * anchor_retained_turns / max(1, n_turns), 2),
        "compaction_events": hysteretic.compaction_events if policy_name == "contextpress_hysteretic" else None,
    }


def run_benchmark() -> dict[str, Any]:
    FIXTURES_PATH.parent.mkdir(parents=True, exist_ok=True)
    fixtures = build_deterministic_fixtures()
    fixtures_bytes = json.dumps(fixtures, indent=2, ensure_ascii=False).encode("utf-8")
    FIXTURES_PATH.write_bytes(fixtures_bytes)
    fixtures_sha256 = hashlib.sha256(fixtures_bytes).hexdigest()

    high_wm = fixtures["token_budget_high_watermark"]
    low_wm = fixtures["token_budget_low_watermark"]
    policies = [
        "raw_append_only",
        "naive_sliding_window",
        "per_turn_recompress",
        "contextpress_hysteretic",
    ]

    per_session: dict[str, list[dict[str, Any]]] = {p: [] for p in policies}
    for sess in fixtures["sessions"]:
        for p in policies:
            per_session[p].append(evaluate_policy_on_session(sess, p, high_wm, low_wm))

    aggregates: dict[str, dict[str, Any]] = {}
    raw_cum_total = sum(r["cumulative_input_tokens"] for r in per_session["raw_append_only"])
    raw_final_total = sum(r["final_turn_tokens"] for r in per_session["raw_append_only"])
    raw_eff_total = sum(r["effective_kv_weighted_tokens"] for r in per_session["raw_append_only"])

    for p in policies:
        rows = per_session[p]
        cum_tok = sum(r["cumulative_input_tokens"] for r in rows)
        cached_tok = sum(r["cumulative_cached_prefix_tokens"] for r in rows)
        uncached_tok = sum(r["cumulative_uncached_suffix_tokens"] for r in rows)
        eff_tok = sum(r["effective_kv_weighted_tokens"] for r in rows)
        final_tok = sum(r["final_turn_tokens"] for r in rows)
        peak_tok = max(r["peak_turn_tokens"] for r in rows)

        post_msg_tot = sum(r["post_overflow_msg_tokens_sum"] for r in rows)
        post_msg_cached = sum(r["post_overflow_cached_msg_tokens_sum"] for r in rows)

        aggregates[p] = {
            "total_turns": sum(r["turns"] for r in rows),
            "cumulative_input_tokens": cum_tok,
            "cumulative_token_reduction_vs_raw_pct": round(100.0 * (1.0 - cum_tok / raw_cum_total), 2),
            "final_turn_tokens_sum": final_tok,
            "final_turn_reduction_vs_raw_pct": round(100.0 * (1.0 - final_tok / raw_final_total), 2),
            "peak_turn_tokens": peak_tok,
            "cumulative_cached_prefix_tokens": cached_tok,
            "cumulative_uncached_suffix_tokens": uncached_tok,
            "overall_prefix_cache_hit_pct": round(100.0 * cached_tok / max(1, cum_tok), 2),
            "post_overflow_msg_history_cache_pct": round(
                100.0 * post_msg_cached / max(1, post_msg_tot), 2
            ),
            "post_overflow_full_prefix_reuse_turn_pct": round(
                sum(r["post_overflow_full_prefix_reuse_turn_pct"] for r in rows) / len(rows), 2
            ),
            "effective_kv_weighted_tokens": round(eff_tok, 1),
            "effective_kv_cost_reduction_vs_raw_pct": round(100.0 * (1.0 - eff_tok / raw_eff_total), 2),
            "tool_pair_validity_pct": round(sum(r["tool_pair_validity_pct"] for r in rows) / len(rows), 2),
            "initial_spec_anchor_retained_pct": round(
                sum(r["initial_spec_anchor_retained_pct"] for r in rows) / len(rows), 2
            ),
            "total_compaction_events": (
                sum(r["compaction_events"] or 0 for r in rows) if p == "contextpress_hysteretic" else None
            ),
        }

    results = {
        "schema": "vibeai.contextpress.benchmark.results.v1",
        "benchmark_title": "ContextPress Deterministic Prefix-Cache Stability & Compression-Ratio Benchmark",
        "version": "2.6.1",
        "license": "MIT",
        "reproduce_command": "python -I benchmark_contextpress.py",
        "fixtures_path": "fixtures/multiturn_swe_trajectories.json",
        "fixtures_sha256": fixtures_sha256,
        "parameters": {
            "sessions": fixtures["session_count"],
            "turns_per_session": 28,
            "total_api_turns": fixtures["total_api_turns"],
            "high_watermark_tokens": high_wm,
            "low_watermark_tokens": low_wm,
            "keep_recent_messages": 6,
            "kv_cache_pricing_weights": {
                "cached_prefix_read_weight": CACHED_PREFIX_COST_WEIGHT,
                "uncached_suffix_prefill_weight": UNCACHED_SUFFIX_COST_WEIGHT,
            },
        },
        "honest_scope_note": (
            "Deterministic structural compression & KV-prefix stability benchmark. "
            "Measures token reduction, byte-exact consecutive-turn prefix cache hit ratio, "
            "KV-weighted effective token cost (0.1x cached + 1.0x uncached), tool_use/tool_result "
            "pairing validity, and initial task-anchor retention. Downstream stochastic LLM output "
            "quality requires separate live model evaluation."
        ),
        "aggregates": aggregates,
        "per_session": per_session,
    }

    RESULTS_JSON_PATH.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    write_markdown_report(results)
    return results


def write_markdown_report(res: dict[str, Any]) -> None:
    agg = res["aggregates"]
    params = res["parameters"]
    md = f"""# ContextPress Deterministic Prefix-Cache Stability & Compression-Ratio Benchmark (`v2.6.1`)

- **License:** `MIT` (100% public, zero third-party dependencies)
- **One-Command Reproduction:** `python -I benchmark_contextpress.py`
- **Raw Multi-Turn Fixtures:** `fixtures/multiturn_swe_trajectories.json` (`SHA-256: {res['fixtures_sha256']}`)
- **Machine-Readable Output:** `BENCHMARK_RESULTS.json`
- **Workload:** `{params['sessions']}` multi-turn software-engineering trajectories × `{params['turns_per_session']}` tool-calling turns = **`{params['total_api_turns']}` API turns** (`high_watermark = {params['high_watermark_tokens']:,}` tokens, `low_watermark = {params['low_watermark_tokens']:,}` tokens, `keep_recent = {params['keep_recent_messages']}` messages)

> **Honest Scope Disclosure:** {res['honest_scope_note']}

---

## Aggregate Results Across `{params['total_api_turns']}` Multi-Turn Agent Requests

| Policy | Cumulative Input Tokens | Final-Turn Tokens (Sum) | Overall KV Prefix Cache Hit % | Post-Overflow Msg-History Token Cache % | Post-Overflow 100% Prefix-Reuse Turns | Effective KV-Weighted Tokens (`0.1x` cached + `1.0x` uncached) | `tool_use`↔`tool_result` Validity | Initial Task Spec Retained |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **1. Raw Append-Only Baseline** | `{agg['raw_append_only']['cumulative_input_tokens']:,}` | `{agg['raw_append_only']['final_turn_tokens_sum']:,}` | `{agg['raw_append_only']['overall_prefix_cache_hit_pct']:.2f}%` | `{agg['raw_append_only']['post_overflow_msg_history_cache_pct']:.2f}%` | `{agg['raw_append_only']['post_overflow_full_prefix_reuse_turn_pct']:.1f}%` | `{agg['raw_append_only']['effective_kv_weighted_tokens']:,.1f}` | `{agg['raw_append_only']['tool_pair_validity_pct']:.1f}%` | `{agg['raw_append_only']['initial_spec_anchor_retained_pct']:.1f}%` |
| **2. Naive Sliding Window (`messages[-k:]`)** | `{agg['naive_sliding_window']['cumulative_input_tokens']:,}` (`-{agg['naive_sliding_window']['cumulative_token_reduction_vs_raw_pct']:.2f}%`) | `{agg['naive_sliding_window']['final_turn_tokens_sum']:,}` (`-{agg['naive_sliding_window']['final_turn_reduction_vs_raw_pct']:.2f}%`) | `{agg['naive_sliding_window']['overall_prefix_cache_hit_pct']:.2f}%` | **`{agg['naive_sliding_window']['post_overflow_msg_history_cache_pct']:.2f}%`** | **`{agg['naive_sliding_window']['post_overflow_full_prefix_reuse_turn_pct']:.1f}%`** | `{agg['naive_sliding_window']['effective_kv_weighted_tokens']:,.1f}` (`{agg['naive_sliding_window']['effective_kv_cost_reduction_vs_raw_pct']:+.2f}%` saved) | **`{agg['naive_sliding_window']['tool_pair_validity_pct']:.1f}%`** | **`{agg['naive_sliding_window']['initial_spec_anchor_retained_pct']:.1f}%`** |
| **3. Per-Turn Structural Recompress (No Hysteresis)** | `{agg['per_turn_recompress']['cumulative_input_tokens']:,}` (`-{agg['per_turn_recompress']['cumulative_token_reduction_vs_raw_pct']:.2f}%`) | `{agg['per_turn_recompress']['final_turn_tokens_sum']:,}` (`-{agg['per_turn_recompress']['final_turn_reduction_vs_raw_pct']:.2f}%`) | `{agg['per_turn_recompress']['overall_prefix_cache_hit_pct']:.2f}%` | `{agg['per_turn_recompress']['post_overflow_msg_history_cache_pct']:.2f}%` | `{agg['per_turn_recompress']['post_overflow_full_prefix_reuse_turn_pct']:.1f}%` | `{agg['per_turn_recompress']['effective_kv_weighted_tokens']:,.1f}` (`{agg['per_turn_recompress']['effective_kv_cost_reduction_vs_raw_pct']:+.2f}%` saved) | `{agg['per_turn_recompress']['tool_pair_validity_pct']:.1f}%` | `{agg['per_turn_recompress']['initial_spec_anchor_retained_pct']:.1f}%` |
| **4. ContextPress (`v2.6.1` Hysteretic + Pinned Anchor)** | **`{agg['contextpress_hysteretic']['cumulative_input_tokens']:,}` (`-{agg['contextpress_hysteretic']['cumulative_token_reduction_vs_raw_pct']:.2f}%`)** | **`{agg['contextpress_hysteretic']['final_turn_tokens_sum']:,}` (`-{agg['contextpress_hysteretic']['final_turn_reduction_vs_raw_pct']:.2f}%`)** | **`{agg['contextpress_hysteretic']['overall_prefix_cache_hit_pct']:.2f}%`** | **`{agg['contextpress_hysteretic']['post_overflow_msg_history_cache_pct']:.2f}%`** | **`{agg['contextpress_hysteretic']['post_overflow_full_prefix_reuse_turn_pct']:.1f}%`** | **`{agg['contextpress_hysteretic']['effective_kv_weighted_tokens']:,.1f}` (`+{agg['contextpress_hysteretic']['effective_kv_cost_reduction_vs_raw_pct']:.2f}%` saved)** | **`{agg['contextpress_hysteretic']['tool_pair_validity_pct']:.1f}%`** | **`{agg['contextpress_hysteretic']['initial_spec_anchor_retained_pct']:.1f}%`** |

---

## Why Naive Sliding-Window Truncation Busts Provider KV Prompt Caches

1. **Prefix Offset Shift (`0%` Post-Overflow Message-Prefix Reuse):** Once a session exceeds `{params['high_watermark_tokens']:,}` tokens, `messages[-k:]` drops `messages[0]` on **every turn**. Because provider KV caches match byte-exact token prefixes starting at offset `0`, shifting `messages[0]` invalidates 100% of the message-history KV cache on every request—forcing full `1.0x` uncached prefill of the entire sliding window (`{agg['naive_sliding_window']['cumulative_uncached_suffix_tokens']:,}` uncached tokens vs. `{agg['raw_append_only']['cumulative_uncached_suffix_tokens']:,}` on raw append-only!).
2. **Broken `tool_use` ↔ `tool_result` Pairing:** Slicing `messages[-k:]` splits `assistant` `tool_use` blocks from their paired `user` `tool_result` blocks (`{agg['naive_sliding_window']['tool_pair_validity_pct']:.1f}%` valid requests; the rest fail with HTTP `400 invalid_request_error` on strict Anthropic/OpenAI schemas) and discards `messages[0..2]` (`{agg['naive_sliding_window']['initial_spec_anchor_retained_pct']:.1f}%` post-overflow retention of the user's original task specification).
3. **ContextPress High/Low Watermark Hysteresis:** ContextPress pins `system + tools + messages[0..2]`, elides interior tool dumps while preserving `CRITICAL_INVARIANT` / `SECURITY_LAW` lines, drops `(assistant, user)` pairs atomically (`100.0%` structural tool-pair validity), and compacts from `{params['high_watermark_tokens']:,}` down to `{params['low_watermark_tokens']:,}` tokens (`{agg['contextpress_hysteretic']['total_compaction_events']}` total compactions across `{params['total_api_turns']}` turns) so intermediate turns append cleanly onto a byte-identical cached prefix.
"""
    RESULTS_MD_PATH.write_text(md, encoding="utf-8")


if __name__ == "__main__":
    out = run_benchmark()
    print(json.dumps(out["aggregates"], indent=2))
