#!/usr/bin/env python3
"""PanelForge v1.0.0 — Multi-Agent Subject-Matter Expert Panel & Doc-Impact Engine.

Shop 1 ($0 MIT Free Forever) tool from vibeaitools.pro.
Grounded in Google's open-source multi-agent research architectures:
  1. Google Agent Development Kit (`google/adk-python` + `adk-recipes` `deep-search`):
     `SequentialAgent` -> `ParallelAgent` (isolated specialist seats) -> `LoopAgent` (critic/refiner).
  2. Google Research `PaperOrchestra` (`google-research/paper-orchestra`) & `Blackboard`:
     Role-specialized decomposition, isolated response boards (zero early groupthink),
     and `AgentReview` adversarial verification prior to synthesis.

Capabilities:
  - Dynamically builds a tailored 4-to-6 seat World-Class Subject-Matter Expert Panel
    for any user research requirement (always including an Adversarial Critic seat).
  - Executes parallel seat research via Google ADK (`--engine adk`), zero-SDK stdlib HTTP
    against Gemini (`--engine gemini`), OpenAI-compatible (`--engine openai`), or local
    air-gapped Ollama (`--engine ollama`), or zero-cost agent-subagent / offline blueprint
    mode (`--engine blueprint`).
  - Synthesizes an evidence-structured `RESEARCH_REPORT.md` + SHA-256 `RESEARCH_RECEIPT.json`.
  - Scans the existing project workspace (`*.md`, `docs/**/*.md`, `STATUS.md`, `HANDOFF*.md`,
    `ARCHITECTURE*.md`, `README.md`, `PLAN.md`, `AGENTS.md`) without modifying a single byte,
    and outputs `DOC_UPDATE_SUGGESTIONS.md` + `DOC_IMPACT_PLAN.json` detailing every existing
    project document and section that should be updated IF the research report is accepted.
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import urllib.error
import urllib.request
from typing import Any

VERSION = "1.0.0"

SKIP_DIRS = frozenset({
    ".git",
    "node_modules",
    "dist",
    "build",
    "target",
    ".astro",
    ".wrangler",
    ".next",
    ".nuxt",
    ".venv",
    "venv",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    "research-out",
})

STOPWORDS = frozenset({
    "about", "above", "after", "again", "against", "all", "also", "always", "among", "and",
    "any", "are", "because", "been", "before", "being", "below", "between", "both", "build",
    "building", "but", "can", "cannot", "could", "current", "data", "design", "does", "doing",
    "done", "down", "during", "each", "either", "ensure", "every", "existing", "file", "files",
    "first", "for", "from", "further", "generate", "generated", "get", "give", "given", "good",
    "have", "having", "here", "high", "how", "into", "its", "just", "keep", "latest", "like",
    "make", "many", "more", "most", "much", "must", "need", "needs", "new", "next", "none",
    "not", "now", "once", "one", "only", "open", "other", "our", "out", "over", "own", "panel",
    "part", "per", "plan", "project", "provide", "report", "reports", "research", "results",
    "right", "run", "same", "section", "see", "should", "show", "some", "source", "state",
    "status", "step", "steps", "such", "summary", "system", "take", "task", "team", "than",
    "that", "the", "their", "them", "then", "there", "these", "they", "this", "those",
    "through", "time", "tool", "tools", "under", "update", "updated", "updates", "use",
    "used", "user", "users", "using", "very", "via", "want", "well", "were", "what", "when",
    "where", "which", "while", "who", "why", "will", "with", "within", "without", "work",
    "world", "would", "your",
})


@dataclass(frozen=True)
class ExpertSeat:
    seat_id: str
    role_title: str
    domain_lens: str
    caliber_archetype: str
    mandate: str
    non_overlap_boundary: str
    search_queries: list[str]
    deliverable_checklist: list[str]


@dataclass
class DocImpactEntry:
    relative_path: str
    doc_role: str
    priority: str
    relevance_score: float
    matched_terms: list[str]
    affected_headings: list[str]
    why_update_needed: str
    suggested_changes: list[str]


DOMAIN_ARCHETYPES: dict[str, dict[str, Any]] = {
    "cryptography_security": {
        "keywords": {
            "crypto", "cryptography", "lattice", "pqc", "ml-kem", "ml-dsa", "slh-dsa", "post-quantum",
            "cipher", "signature", "tls", "jwt", "hmac", "auth", "oauth", "turnstile", "waf", "xss",
            "injection", "zero-trust", "cbom", "nist", "fips", "cve", "threat", "security", "key",
        },
        "title": "Chair of Cryptographic Foundations & Protocol Security",
        "lens": "Mathematical hardness, concrete bit-security margins, side-channels & wire-protocol safety",
        "caliber": "Principal Cryptographer & IETF/NIST Security Reviewer",
        "mandate": "Analyze concrete vs. asymptotic security bounds, threat models, key lifecycles, and fail-closed protocol invariants.",
        "boundary": "Focus strictly on cryptographic primitives, attack surfaces, and protocol guarantees; leave UI/pricing to product seats.",
    },
    "formal_verification_math": {
        "keywords": {
            "formal", "lean", "lean4", "z3", "smt", "tla", "tla+", "proof", "theorem", "unsat",
            "verified", "verification", "kernel", "axiom", "math", "spectral", "matrix", "submodular",
            "algorithm", "complexity", "invariant", "soundness",
        },
        "title": "Chief of Formal Verification, Mechanized Proofs & TCB Auditing",
        "lens": "Trusted Computing Base (TCB), specification non-vacuity, decidable invariants & proof soundness",
        "caliber": "Lead Formal-Methods & Proof-Kernel Engineer",
        "mandate": "Audit specification-to-implementation gaps, hidden assumptions, vacuous premises, and deterministic machine-checkable invariants.",
        "boundary": "Audit logical soundness, model assumptions, and TCB boundaries without duplicating high-level market copy.",
    },
    "systems_cloud_architecture": {
        "keywords": {
            "rust", "wasm", "webassembly", "cloudflare", "worker", "workers", "edge", "d1", "sqlite",
            "postgres", "database", "latency", "memory", "cpu", "concurrency", "docker", "linux",
            "windows", "cli", "binary", "performance", "scale", "serverless", "infra", "architecture",
        },
        "title": "Principal Systems, Runtime & Edge Infrastructure Architect",
        "lens": "Latency budgets, memory safety, concurrency, resource quotas & zero-downtime deployment",
        "caliber": "Distinguished Systems & Distributed-Infrastructure Engineer",
        "mandate": "Evaluate concrete CPU/RAM/IO budgets, quota limits, failure modes, and clean drop-in implementation architecture.",
        "boundary": "Own concrete runtime mechanics, schemas, and code structure; defer GTM positioning to the strategy seat.",
    },
    "ai_agents_orchestration": {
        "keywords": {
            "agent", "agents", "multiagent", "multi-agent", "adk", "mcp", "llm", "ollama", "prompt",
            "context", "token", "tokens", "rag", "eval", "benchmark", "hallucination", "claude",
            "codex", "gemini", "cursor", "subagent", "workflow", "orchestration", "swarm",
        },
        "title": "Lead Multi-Agent Orchestration & Context-Engineering Researcher",
        "lens": "Google ADK (`Sequential`/`Parallel`/`Loop`), Blackboard isolation, token economics & grounding",
        "caliber": "Staff AI Agent Systems & Evaluation Scientist",
        "mandate": "Design low-token, non-groupthink agent topologies, deterministic tool contracts, and measurable evaluation rubrics.",
        "boundary": "Focus on agent coordination, context compression, and evaluation fidelity rather than billing/legal operations.",
    },
    "frontend_developer_ux": {
        "keywords": {
            "ui", "ux", "frontend", "astro", "react", "css", "canvas", "motion", "animation",
            "design", "layout", "mobile", "responsive", "accessibility", "lcp", "cls", "web",
            "landing", "storefront", "conversion", "onboarding", "sandbox", "playground",
        },
        "title": "Principal Developer-Experience (DX) & Performance UI Architect",
        "lens": "Zero-jargon progressive disclosure, Core Web Vitals, interactive sandboxes & cognitive load",
        "caliber": "Design-Systems & Web-Performance Lead",
        "mandate": "Ensure developer-facing surfaces communicate value in <5 seconds with zero layout collisions and sub-second load speed.",
        "boundary": "Focus on human comprehension, interaction flows, and rendering performance.",
    },
    "commerce_compliance_strategy": {
        "keywords": {
            "pricing", "price", "market", "buyer", "customer", "saas", "monetization", "checkout",
            "payment", "payments", "dodo", "stripe", "tax", "vat", "gst", "license", "mit",
            "open-source", "gtm", "launch", "competitor", "positioning", "roi", "revenue",
        },
        "title": "Category-Design, Commercial Strategy & Licensing Lead",
        "lens": "Developer trust gates, open-core vs. one-time economics, MoR compliance & competitive moat",
        "caliber": "Principal DevTools Product Strategist",
        "mandate": "Map technical capabilities to sharp buyer pain, anti-cannibalization boundaries, and sustainable unit economics.",
        "boundary": "Own buyer psychology, packaging, and adoption dynamics; never invent unverified technical claims.",
    },
}


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_text(text: str) -> str:
    return sha256_bytes(text.encode("utf-8"))


def extract_keywords(text: str, limit: int = 24) -> list[str]:
    tokens = re.findall(r"[a-zA-Z][a-zA-Z0-9_-]{2,}", text.lower())
    counts: dict[str, int] = {}
    for tok in tokens:
        clean = tok.strip("-_")
        if len(clean) < 3 or clean in STOPWORDS or clean.isdigit():
            continue
        counts[clean] = counts.get(clean, 0) + 1
    ranked = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
    return [k for k, _ in ranked[:limit]]


def compose_expert_panel(
    topic: str,
    requirements: str = "",
    num_seats: int = 4,
    custom_domains: list[str] | None = None,
) -> list[ExpertSeat]:
    """Dynamically builds an orthogonal World-Class Subject-Matter Expert Panel."""
    num_seats = max(3, min(6, int(num_seats)))
    combined = f"{topic}\n{requirements}".strip()
    topic_terms = set(extract_keywords(combined, limit=40))
    raw_words = set(re.findall(r"[a-z0-9_-]+", combined.lower()))
    all_signal = topic_terms | raw_words

    scored: list[tuple[int, str]] = []
    for dom_key, spec in DOMAIN_ARCHETYPES.items():
        overlap = len(all_signal & spec["keywords"])
        if custom_domains and any(cd.lower() in dom_key for cd in custom_domains):
            overlap += 10
        scored.append((overlap, dom_key))
    scored.sort(key=lambda item: (-item[0], item[1]))

    # Reserve 1 mandatory seat for the Adversarial Critic & Red-Team Auditor
    specialist_slots = num_seats - 1
    chosen_keys = [dom_key for score, dom_key in scored if score > 0][:specialist_slots]

    # Fill remaining slots with high-leverage default engineering/strategy archetypes
    fallback_order = [
        "systems_cloud_architecture",
        "ai_agents_orchestration",
        "commerce_compliance_strategy",
        "formal_verification_math",
        "cryptography_security",
        "frontend_developer_ux",
    ]
    for fb in fallback_order:
        if len(chosen_keys) >= specialist_slots:
            break
        if fb not in chosen_keys:
            chosen_keys.append(fb)

    short_topic = topic.strip().rstrip(".")
    top_terms = extract_keywords(combined, limit=6)
    term_str = " ".join(top_terms[:4]) if top_terms else short_topic[:50]

    seats: list[ExpertSeat] = []
    for idx, dom_key in enumerate(chosen_keys, start=1):
        spec = DOMAIN_ARCHETYPES[dom_key]
        seats.append(
            ExpertSeat(
                seat_id=f"seat-{idx}",
                role_title=spec["title"],
                domain_lens=spec["lens"],
                caliber_archetype=spec["caliber"],
                mandate=f"{spec['mandate']} Applied specifically to: {short_topic}.",
                non_overlap_boundary=spec["boundary"],
                search_queries=[
                    f"{term_str} {dom_key.replace('_', ' ')} primary sources 2025 2026",
                    f"{short_topic[:60]} benchmarks limitations production architecture",
                ],
                deliverable_checklist=[
                    "1. First-principles ground truth & verified primary-source mechanisms",
                    "2. Concrete numbers, bounds, or architectural trade-offs (zero hand-waving)",
                    "3. Actionable implementation recommendations within scope",
                ],
            )
        )

    # Mandatory final seat: Adversarial Skeptic, Edge-Case & Assumption Critic (PaperOrchestra AgentReview)
    seats.append(
        ExpertSeat(
            seat_id=f"seat-{len(seats) + 1}",
            role_title="Adversarial Red-Team, Assumption Critic & Failure-Mode Auditor",
            domain_lens="Counterexamples, hidden costs, security/spec traps, Hype-vs-Reality separation",
            caliber_archetype="Principal Security & Epistemic Red-Team Lead",
            mandate=(
                f"Challenge optimistic assumptions on '{short_topic}'. Hunt for subtle edge cases, "
                "unverified claims, specification traps, quota/cost blowups, and maintenance hazards."
            ),
            non_overlap_boundary=(
                "Operate strictly as an independent devil's advocate and verification gate; "
                "flag every claim that lacks primary evidence or concrete bounds."
            ),
            search_queries=[
                f"{term_str} vulnerabilities failure modes postmortem limitations",
                f"{short_topic[:60]} criticisms counterexamples hidden costs",
            ],
            deliverable_checklist=[
                "1. Top 3 non-obvious blind spots or failure modes other experts often miss",
                "2. Strict separation of [VERIFIED] facts vs. [UNPROVEN / OPEN] assumptions",
                "3. Fail-closed guardrails required before shipping to production",
            ],
        )
    )
    return seats


def classify_doc_role(rel_path: str) -> str:
    low = rel_path.lower().replace("\\", "/")
    name = Path(low).name
    if "handoff" in name or "status" in name:
        return "handoff_and_status_ledger"
    if "agent" in name or "skill" in name or "claude" in name:
        return "agent_coordination_rules"
    if "arch" in name or "design" in name:
        return "architecture_and_design_spec"
    if "market" in name or "req" in name or "mrd" in name or "ecommerce" in name:
        return "product_and_market_requirements"
    if "verify" in name or "security" in name or "shield" in name or "claims" in name:
        return "security_and_verification_ledger"
    if "plan" in name or "roadmap" in name or "blocker" in name:
        return "implementation_roadmap"
    if name.startswith("readme"):
        return "developer_readme"
    return "project_documentation"


def parse_markdown_headings(content: str, max_headings: int = 12) -> list[str]:
    headings: list[str] = []
    for line in content.splitlines():
        m = re.match(r"^(#{1,3})\s+(.+?)\s*$", line)
        if m:
            headings.append(f"{m.group(1)} {m.group(2).strip()}")
            if len(headings) >= max_headings:
                break
    return headings


def scan_workspace_doc_impacts(
    workspace_dir: Path,
    topic: str,
    report_text: str,
    exclude_dir: Path | None = None,
    max_results: int = 15,
) -> list[DocImpactEntry]:
    """Read-only scan of existing project .md docs to recommend updates if report is accepted."""
    workspace_dir = workspace_dir.resolve()
    exclude_resolved = exclude_dir.resolve() if exclude_dir else None

    signal_terms = extract_keywords(f"{topic}\n{topic}\n{report_text}", limit=32)
    signal_set = set(signal_terms)
    topic_core = set(extract_keywords(topic, limit=12))

    md_files: list[Path] = []
    for root, dirs, files in os.walk(workspace_dir):
        dirs[:] = [
            d for d in sorted(dirs)
            if d not in SKIP_DIRS and not d.startswith(".system")
        ]
        root_path = Path(root).resolve()
        if exclude_resolved and (root_path == exclude_resolved or exclude_resolved in root_path.parents):
            dirs[:] = []
            continue
        for fname in sorted(files):
            if fname.lower().endswith(".md"):
                md_files.append(root_path / fname)

    impacts: list[DocImpactEntry] = []
    for fpath in md_files:
        try:
            raw = fpath.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue

        rel = fpath.relative_to(workspace_dir).as_posix()
        role = classify_doc_role(rel)
        headings = parse_markdown_headings(raw, max_headings=20)
        doc_words = set(re.findall(r"[a-z0-9_-]{3,}", raw.lower()))

        matched_core = sorted(topic_core & doc_words)
        matched_all = sorted(signal_set & doc_words)

        # Base relevance from topical overlap + structural ledger importance
        role_boost = 0.0
        if role == "handoff_and_status_ledger":
            role_boost = 2.2
        elif role in ("architecture_and_design_spec", "implementation_roadmap", "developer_readme"):
            role_boost = 1.4
        elif role in ("product_and_market_requirements", "security_and_verification_ledger", "agent_Coordination_rules"):
            role_boost = 1.2

        raw_score = len(matched_core) * 2.0 + len(matched_all) * 0.55 + role_boost
        if len(matched_all) == 0 and role != "handoff_and_status_ledger":
            continue

        score = round(min(10.0, raw_score), 2)
        if score < 1.8:
            continue

        if score >= 5.5 or (role == "handoff_and_status_ledger" and len(matched_all) >= 1):
            priority = "HIGH"
        elif score >= 3.2:
            priority = "MEDIUM"
        else:
            priority = "LOW"

        # Match specific headings in this doc that touch the research terms
        relevant_headings: list[str] = []
        for h in headings:
            h_words = set(re.findall(r"[a-z0-9_-]{3,}", h.lower()))
            if h_words & (topic_core | set(matched_all[:10])):
                relevant_headings.append(h)
        if not relevant_headings and headings:
            relevant_headings = headings[:2]

        why_map = {
            "handoff_and_status_ledger": (
                "Tracks active project state, milestones, and cross-agent handoff context; "
                "must record accepted architectural decisions or queued backlog items."
            ),
            "architecture_and_design_spec": (
                "Defines system topology and invariants that overlap with findings in this research report."
            ),
            "product_and_market_requirements": (
                "Governs product scope, positioning, or user requirements impacted by the research conclusions."
            ),
            "security_and_verification_ledger": (
                "Documents threat models, verification baselines, or supported-claim boundaries touched by the report."
            ),
            "implementation_roadmap": (
                "Contains phased milestones or blockers that should reflect new accepted tasks or reprioritization."
            ),
            "developer_readme": (
                "Primary developer entry point; update if CLI flags, setup steps, or supported features change."
            ),
            "agent_Coordination_rules": (
                "Defines agent rules/skills that should incorporate new guardrails if accepted."
            ),
        }
        why = why_map.get(role, "Shares domain concepts with the research topic and may drift if left un-synced.")

        suggestions = [
            f"Review section(s) {', '.join(f'`{h}`' for h in relevant_headings[:3]) or 'top-level summary'} against the accepted findings on **{topic}**.",
        ]
        if matched_core:
            suggestions.append(
                f"Reconcile existing statements around {', '.join(f'`{t}`' for t in matched_core[:5])} with the report's verified bounds and blind spots."
            )
        if role == "handoff_and_status_ledger":
            suggestions.append(
                "Append a dated sync entry linking `RESEARCH_REPORT.md` and classify follow-up work as `[ACCEPTED]` vs. `[DEFERRED]`."
            )
        else:
            suggestions.append(
                "Add a cross-reference to `RESEARCH_REPORT.md` so future contributors and AI agents inherit the primary-source rationale."
            )

        impacts.append(
            DocImpactEntry(
                relative_path=rel,
                doc_role=role,
                priority=priority,
                relevance_score=score,
                matched_terms=matched_all[:10],
                affected_headings=relevant_headings[:4],
                why_update_needed=why,
                suggested_changes=suggestions,
            )
        )

    prio_rank = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}
    impacts.sort(key=lambda x: (prio_rank.get(x.priority, 3), -x.relevance_score, x.relative_path))
    return impacts[:max_results]


def build_seat_prompt(topic: str, requirements: str, seat: ExpertSeat) -> str:
    req_block = f"\nAdditional Requirements / Context:\n{requirements.strip()}\n" if requirements.strip() else ""
    queries = "\n".join(f"  - {q}" for q in seat.search_queries)
    checklist = "\n".join(f"  {c}" for c in seat.deliverable_checklist)
    return (
        f"You are **{seat.seat_id.upper()}: {seat.role_title}** ({seat.caliber_archetype}).\n"
        f"Analytical Lens: {seat.domain_lens}\n\n"
        f"Research Topic:\n{topic.strip()}\n"
        f"{req_block}\n"
        f"Your Strict Seat Mandate:\n{seat.mandate}\n\n"
        f"Non-Overlap / Anti-Groupthink Boundary:\n{seat.non_overlap_boundary}\n\n"
        f"Recommended Primary-Source Search Angles:\n{queries}\n\n"
        f"Required Output Structure (Markdown, high-signal, zero fluff):\n"
        f"{checklist}\n"
        "  4. Explicitly tag claims as `[VERIFIED]` (with concrete mechanism/citation) or `[OPEN ASSUMPTION]`.\n"
    )


def call_llm_stdlib(engine: str, model: str, system_prompt: str, user_prompt: str, timeout_sec: int = 90) -> str:
    """Zero-dependency stdlib HTTP caller supporting Gemini, OpenAI-compatible, and local Ollama."""
    if engine == "gemini":
        api_key = os.environ.get("GEMINI_API_KEY", "").strip()
        if not api_key:
            raise RuntimeError("GEMINI_API_KEY environment variable is required for --engine gemini")
        eff_model = model or "gemini-2.5-flash"
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{eff_model}:generateContent?key={api_key}"
        payload = {
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {"temperature": 0.2},
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        parts = body.get("candidates", [{}])[0].get("content", {}).get("parts", [])
        return "\n".join(p.get("text", "") for p in parts if "text" in p).strip()

    if engine == "openai":
        api_key = os.environ.get("OPENAI_API_KEY", "").strip()
        if not api_key:
            raise RuntimeError("OPENAI_API_KEY environment variable is required for --engine openai")
        base_url = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
        eff_model = model or "gpt-4o-mini"
        payload = {
            "model": eff_model,
            "temperature": 0.2,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        req = urllib.request.Request(
            f"{base_url}/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {api_key}",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        return str(body["choices"][0]["message"]["content"]).strip()

    if engine == "ollama":
        host = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
        eff_model = model or "qwen2.5-coder:3b"
        payload = {
            "model": eff_model,
            "stream": False,
            "options": {"temperature": 0.2},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        req = urllib.request.Request(
            f"{host}/api/chat",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        return str(body.get("message", {}).get("content", "")).strip()

    raise ValueError(f"Unsupported live engine: {engine}")


def render_panel_charter_md(topic: str, requirements: str, seats: list[ExpertSeat], ts_utc: str) -> str:
    lines = [
        f"# PanelForge Expert-Panel Charter — {topic}",
        "",
        f"- **Generated (UTC):** `{ts_utc}`",
        f"- **Architecture:** Google ADK (`SequentialAgent` → `ParallelAgent` → `LoopAgent` `AgentReview`) + `PaperOrchestra` Isolated Blackboard",
        f"- **Delegated Panel Size:** `{len(seats)}` Orthogonal Specialist Seats (incl. Mandatory Adversarial Red-Team Seat)",
        "",
    ]
    if requirements.strip():
        lines.extend(["## Research Requirements & Constraints", "", requirements.strip(), ""])

    lines.extend([
        "## Delegated Subject-Matter Expert Roster",
        "",
        "| Seat | Role Title | Analytical Lens | Non-Overlap Scope Boundary |",
        "| :--- | :--- | :--- | :--- |",
    ])
    for s in seats:
        lines.append(f"| `{s.seat_id}` | **{s.role_title}** | {s.domain_lens} | {s.non_overlap_boundary} |")

    lines.extend(["", "## Per-Seat Subagent Dispatch Prompts (Isolated `ParallelAgent` Stage)", ""])
    for s in seats:
        lines.extend([
            f"### `{s.seat_id}` — {s.role_title}",
            "",
            "```text",
            build_seat_prompt(topic, requirements, s),
            "```",
            "",
        ])
    return "\n".join(lines)


def render_doc_impact_md(topic: str, workspace_dir: Path, impacts: list[DocImpactEntry], ts_utc: str) -> str:
    lines = [
        f"# Documentation Impact & Update Advisor — {topic}",
        "",
        f"- **Scanned Workspace:** `.` (`{len(impacts)}` impacted Markdown document(s) identified)",
        f"- **Generated (UTC):** `{ts_utc}`",
        "",
        "> [!IMPORTANT]",
        "> **Human Acceptance Gate (Zero Automatic Mutation):** PanelForge did **not** modify any existing project files. Review `RESEARCH_REPORT.md` first; **if accepted**, update the project documents below so human contributors and coding agents stay 100% synchronized.",
        "",
    ]

    if not impacts:
        lines.extend([
            "No existing `.md` project documentation files matched this topic above the relevance threshold. Consider creating a new `docs/ADR-001.md` architecture decision record if accepted.",
            "",
        ])
        return "\n".join(lines)

    lines.extend([
        "## Summary Impact Matrix",
        "",
        "| Priority | Existing Document | Role | Score | Key Matched Concepts |",
        "| :---: | :--- | :--- | :---: | :--- |",
    ])
    for imp in impacts:
        terms = ", ".join(f"`{t}`" for t in imp.matched_terms[:5]) or "*(structural ledger)*"
        lines.append(
            f"| **{imp.priority}** | `{imp.relative_path}` | `{imp.doc_role}` | `{imp.relevance_score}` | {terms} |"
        )

    lines.extend(["", "## Detailed File-by-File Update Recommendations (If Accepted)", ""])
    for imp in impacts:
        headings_str = ", ".join(f"`{h}`" for h in imp.affected_headings) if imp.affected_headings else "*(Top-level document)*"
        lines.extend([
            f"### [{imp.priority}] `{imp.relative_path}`",
            f"- **Document Role:** `{imp.doc_role}`",
            f"- **Affected Section(s):** {headings_str}",
            f"- **Why Update Is Needed:** {imp.why_update_needed}",
            "- **Recommended Edits Upon Acceptance:**",
        ])
        for chg in imp.suggested_changes:
            lines.append(f"  - {chg}")
        lines.append("")

    return "\n".join(lines)


def synthesize_deterministic_report(
    topic: str,
    requirements: str,
    seats: list[ExpertSeat],
    seat_memos: dict[str, str],
    impacts: list[DocImpactEntry],
    ts_utc: str,
    synthesized_narrative: str | None = None,
) -> str:
    """Compiles seat memos + AgentReview verification summary into RESEARCH_REPORT.md."""
    verified_points: list[str] = []
    open_points: list[str] = []
    urls_found: list[str] = []

    for sid, memo in seat_memos.items():
        for line in memo.splitlines():
            stripped = line.strip(" -*\t")
            if "[VERIFIED]" in line and len(stripped) > 12:
                verified_points.append(f"(`{sid}`) {stripped}")
            elif ("[OPEN" in line or "[UNPROVEN" in line or "[ASSUMPTION" in line) and len(stripped) > 12:
                open_points.append(f"(`{sid}`) {stripped}")
        for u in re.findall(r"https?://[^\s)>\]\"']+", memo):
            if u not in urls_found:
                urls_found.append(u)

    lines = [
        f"# Multi-Agent Expert-Panel Research Report: {topic}",
        "",
        f"- **Generated (UTC):** `{ts_utc}`",
        f"- **Framework:** PanelForge v{VERSION} (Google ADK `Sequential` → `Parallel` → `Loop` `AgentReview` Pattern)",
        f"- **Expert Seats Synthesized:** `{len(seat_memos)}/{len(seats)}`",
        f"- **Impacted Project Docs Identified:** `{len(impacts)}` (see companion `DOC_UPDATE_SUGGESTIONS.md`)",
        "",
        "---",
        "",
    ]

    if synthesized_narrative:
        lines.extend([
            "## 1. Cross-Seat Synthesis & `AgentReview` Verdict",
            "",
            synthesized_narrative.strip(),
            "",
            "---",
            "",
        ])
    else:
        lines.extend([
            "## 1. Executive Synthesis & Epistemic Ledger",
            "",
            f"This report aggregates `{len(seat_memos)}` isolated specialist memos across orthogonal analytical lenses (`"
            + "`, `".join(s.role_title for s in seats)
            + "`).",
            "",
        ])
        if verified_points:
            lines.append("### Verified Findings (`[VERIFIED]`)")
            for vp in verified_points[:12]:
                lines.append(f"- {vp}")
            lines.append("")
        if open_points:
            lines.append("### Open Assumptions & Unresolved Risks (`[OPEN / UNPROVEN]`)")
            for op in open_points[:10]:
                lines.append(f"- {op}")
            lines.append("")
        if not verified_points and not open_points:
            lines.extend([
                "> *Note: Populate `seats/seat-*.md` via your coding agent's parallel subagents or run `panel_forge.py run --engine gemini|openai|ollama|adk` to execute live LLM synthesis.*",
                "",
            ])

    lines.extend(["## 2. Individual Specialist Seat Memos (Isolated Blackboard `βr`)", ""])
    for s in seats:
        memo_body = seat_memos.get(s.seat_id, "_Pending execution._").strip()
        lines.extend([
            f"### `{s.seat_id}` — {s.role_title}",
            f"*Lens: {s.domain_lens}*",
            "",
            memo_body,
            "",
        ])

    if urls_found:
        lines.extend(["## 3. Referenced Primary Sources", ""])
        for idx, u in enumerate(urls_found[:25], start=1):
            lines.append(f"{idx}. {u}")
        lines.append("")

    lines.extend([
        "## 4. Next Step Upon Acceptance: Documentation Sync",
        "",
        f"If you accept the recommendations in this report, review **`DOC_UPDATE_SUGGESTIONS.md`** (`{len(impacts)}` existing project document(s) flagged with exact affected headings and suggested edits).",
        "",
    ])
    return "\n".join(lines)


def write_session_artifacts(
    out_dir: Path,
    workspace_dir: Path,
    topic: str,
    requirements: str,
    seats: list[ExpertSeat],
    seat_memos: dict[str, str],
    synthesized_narrative: str | None = None,
) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    seats_dir = out_dir / "seats"
    seats_dir.mkdir(parents=True, exist_ok=True)
    ts_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    charter_json = {
        "schema": "vibeai.panelforge.charter.v1",
        "version": VERSION,
        "generated_utc": ts_utc,
        "topic": topic,
        "requirements": requirements,
        "architecture": "google-adk-sequential-parallel-loop + paperorchestra-agentreview",
        "seats": [asdict(s) for s in seats],
    }
    charter_json_path = out_dir / "PANEL_CHARTER.json"
    charter_md_path = out_dir / "PANEL_CHARTER.md"
    charter_json_path.write_text(json.dumps(charter_json, indent=2) + "\n", encoding="utf-8")
    charter_md_path.write_text(render_panel_charter_md(topic, requirements, seats, ts_utc), encoding="utf-8")

    for s in seats:
        seat_file = seats_dir / f"{s.seat_id}.md"
        if s.seat_id in seat_memos:
            seat_file.write_text(seat_memos[s.seat_id].rstrip() + "\n", encoding="utf-8")
        elif not seat_file.exists():
            template = (
                f"# {s.seat_id.upper()} Memo — {s.role_title}\n\n"
                f"<!-- Dispatch Prompt:\n{build_seat_prompt(topic, requirements, s)}\n-->\n\n"
                "- `[VERIFIED]` Pending specialist subagent or live LLM run.\n"
                "- `[OPEN ASSUMPTION]` Pending adversarial cross-check.\n"
            )
            seat_file.write_text(template, encoding="utf-8")
            seat_memos[s.seat_id] = template

    combined_memo_text = "\n\n".join(seat_memos.values())
    if synthesized_narrative:
        combined_memo_text = synthesized_narrative + "\n\n" + combined_memo_text

    impacts = scan_workspace_doc_impacts(
        workspace_dir=workspace_dir,
        topic=topic,
        report_text=combined_memo_text,
        exclude_dir=out_dir,
    )

    report_md = synthesize_deterministic_report(
        topic=topic,
        requirements=requirements,
        seats=seats,
        seat_memos=seat_memos,
        impacts=impacts,
        ts_utc=ts_utc,
        synthesized_narrative=synthesized_narrative,
    )
    report_path = out_dir / "RESEARCH_REPORT.md"
    report_path.write_text(report_md, encoding="utf-8")

    doc_sug_md = render_doc_impact_md(topic, workspace_dir, impacts, ts_utc)
    doc_sug_path = out_dir / "DOC_UPDATE_SUGGESTIONS.md"
    doc_sug_path.write_text(doc_sug_md, encoding="utf-8")

    doc_plan_json = {
        "schema": "vibeai.panelforge.doc_impact.v1",
        "generated_utc": ts_utc,
        "topic": topic,
        "auto_modified_existing_docs": False,
        "impacted_count": len(impacts),
        "impacts": [asdict(i) for i in impacts],
    }
    doc_plan_path = out_dir / "DOC_IMPACT_PLAN.json"
    doc_plan_path.write_text(json.dumps(doc_plan_json, indent=2) + "\n", encoding="utf-8")

    receipt = {
        "schema": "vibeai.panelforge.receipt.v1",
        "version": VERSION,
        "generated_utc": ts_utc,
        "seat_count": len(seats),
        "impacted_docs_count": len(impacts),
        "artifacts": {
            "PANEL_CHARTER.json": sha256_bytes(charter_json_path.read_bytes()),
            "PANEL_CHARTER.md": sha256_bytes(charter_md_path.read_bytes()),
            "RESEARCH_REPORT.md": sha256_bytes(report_path.read_bytes()),
            "DOC_UPDATE_SUGGESTIONS.md": sha256_bytes(doc_sug_path.read_bytes()),
            "DOC_IMPACT_PLAN.json": sha256_bytes(doc_plan_path.read_bytes()),
        },
    }
    receipt_path = out_dir / "RESEARCH_RECEIPT.json"
    receipt_path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    return receipt


def cmd_plan(args: argparse.Namespace) -> int:
    seats = compose_expert_panel(args.topic, args.requirements, args.seats)
    out_dir = Path(args.out)
    ws_dir = Path(args.workspace)
    receipt = write_session_artifacts(out_dir, ws_dir, args.topic, args.requirements, seats, {})
    print(json.dumps({"ok": True, "mode": "plan", "out": str(out_dir), "receipt": receipt}, indent=2))
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    seats = compose_expert_panel(args.topic, args.requirements, args.seats)
    out_dir = Path(args.out)
    ws_dir = Path(args.workspace)
    engine = args.engine.lower()

    if engine == "blueprint":
        receipt = write_session_artifacts(out_dir, ws_dir, args.topic, args.requirements, seats, {})
        print(json.dumps({"ok": True, "engine": "blueprint", "out": str(out_dir), "receipt": receipt}, indent=2))
        return 0

    if engine == "adk":
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
        from adk_pipeline.agent import run_adk_research_session  # type: ignore

        seat_memos, synth = run_adk_research_session(
            topic=args.topic,
            requirements=args.requirements,
            seats=[asdict(s) for s in seats],
            model=args.model or "gemini-2.5-flash",
        )
        receipt = write_session_artifacts(out_dir, ws_dir, args.topic, args.requirements, seats, seat_memos, synth)
        print(json.dumps({"ok": True, "engine": "adk", "out": str(out_dir), "receipt": receipt}, indent=2))
        return 0

    # ParallelAgent execution over stdlib HTTP (gemini | openai | ollama)
    seat_memos: dict[str, str] = {}
    with ThreadPoolExecutor(max_workers=min(len(seats), 6)) as pool:
        fut_map = {
            pool.submit(
                call_llm_stdlib,
                engine,
                args.model,
                f"You are {s.role_title} ({s.caliber_archetype}). Be rigorous, cite concrete mechanisms, and never invent evidence.",
                build_seat_prompt(args.topic, args.requirements, s),
            ): s
            for s in seats
        }
        for fut in as_completed(fut_map):
            seat = fut_map[fut]
            seat_memos[seat.seat_id] = fut.result()

    # LoopAgent AgentReview + Synthesis pass (2-step Critic -> Refiner)
    joined_memos = "\n\n".join(f"### {sid}\n{txt}" for sid, txt in sorted(seat_memos.items()))
    critique = call_llm_stdlib(
        engine,
        args.model,
        "You are an Adversarial Peer Reviewer (`AgentReview`). Identify contradictions, unverified claims, and blind spots across the specialist memos.",
        f"Topic: {args.topic}\n\nSpecialist Memos:\n{joined_memos}",
    )
    synthesized = call_llm_stdlib(
        engine,
        args.model,
        "You are the Principal Research Chair. Synthesize the specialist memos and peer-review critique into an executive verdict separating Verified Consensus, Non-Obvious Blind Spots, Action Plan, and Open Decisions.",
        f"Topic: {args.topic}\nRequirements: {args.requirements}\n\nSpecialist Memos:\n{joined_memos}\n\nPeer-Review Critique:\n{critique}",
    )

    receipt = write_session_artifacts(out_dir, ws_dir, args.topic, args.requirements, seats, seat_memos, synthesized)
    print(json.dumps({"ok": True, "engine": engine, "out": str(out_dir), "receipt": receipt}, indent=2))
    return 0


def cmd_compile(args: argparse.Namespace) -> int:
    out_dir = Path(args.session)
    charter_path = out_dir / "PANEL_CHARTER.json"
    if not charter_path.exists():
        print(f"Error: {charter_path} not found. Run `plan` first.", file=sys.stderr)
        return 2
    charter = json.loads(charter_path.read_text(encoding="utf-8"))
    seats = [ExpertSeat(**s) for s in charter["seats"]]
    seat_memos: dict[str, str] = {}
    for s in seats:
        sf = out_dir / "seats" / f"{s.seat_id}.md"
        if sf.exists():
            seat_memos[s.seat_id] = sf.read_text(encoding="utf-8", errors="replace")

    synth_path = out_dir / "SYNTHESIS_OVERRIDE.md"
    synth = synth_path.read_text(encoding="utf-8", errors="replace") if synth_path.exists() else None
    receipt = write_session_artifacts(
        out_dir=out_dir,
        workspace_dir=Path(args.workspace),
        topic=charter["topic"],
        requirements=charter.get("requirements", ""),
        seats=seats,
        seat_memos=seat_memos,
        synthesized_narrative=synth,
    )
    print(json.dumps({"ok": True, "mode": "compile", "session": str(out_dir), "receipt": receipt}, indent=2))
    return 0


def cmd_doc_impact(args: argparse.Namespace) -> int:
    report_text = Path(args.report).read_text(encoding="utf-8", errors="replace") if args.report else ""
    impacts = scan_workspace_doc_impacts(
        workspace_dir=Path(args.workspace),
        topic=args.topic,
        report_text=report_text,
    )
    ts_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    md = render_doc_impact_md(args.topic, Path(args.workspace), impacts, ts_utc)
    if args.out:
        out_p = Path(args.out)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(md, encoding="utf-8")
    print(json.dumps({"ok": True, "impacted_count": len(impacts), "impacts": [asdict(i) for i in impacts]}, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="panel_forge",
        description="PanelForge v1.0.0 — Google ADK / PaperOrchestra Multi-Agent Expert Panel & Doc-Impact Tool",
    )
    sub = p.add_subparsers(dest="cmd", required=True)

    p_plan = sub.add_parser("plan", help="Compose expert panel charter, seat prompts, and initial doc-impact scan")
    p_plan.add_argument("--topic", required=True, help="Research question or technical objective")
    p_plan.add_argument("--requirements", default="", help="Constraints, stack details, or evaluation goals")
    p_plan.add_argument("--seats", type=int, default=4, help="Number of expert seats (3..6, default 4)")
    p_plan.add_argument("--workspace", default=".", help="Project workspace root to scan for existing .md docs")
    p_plan.add_argument("--out", default="./research-out", help="Output directory for research session artifacts")

    p_run = sub.add_parser("run", help="Assemble expert panel, execute research, and generate report + doc updates")
    p_run.add_argument("--topic", required=True, help="Research question or technical objective")
    p_run.add_argument("--requirements", default="", help="Constraints, stack details, or evaluation goals")
    p_run.add_argument("--seats", type=int, default=4, help="Number of expert seats (3..6, default 4)")
    p_run.add_argument(
        "--engine",
        choices=["blueprint", "adk", "gemini", "openai", "ollama"],
        default="blueprint",
        help="Execution runtime (blueprint=0-cost offline/subagent pack; adk=google-adk; gemini/openai/ollama=live)",
    )
    p_run.add_argument("--model", default="", help="Optional model name override")
    p_run.add_argument("--workspace", default=".", help="Project workspace root to scan for existing .md docs")
    p_run.add_argument("--out", default="./research-out", help="Output directory for research session artifacts")

    p_comp = sub.add_parser("compile", help="Compile completed seats/*.md memos into RESEARCH_REPORT.md + doc plan")
    p_comp.add_argument("--session", required=True, help="Session directory containing PANEL_CHARTER.json & seats/")
    p_comp.add_argument("--workspace", default=".", help="Project workspace root to scan for existing .md docs")

    p_doc = sub.add_parser("doc-impact", help="Scan existing project docs and suggest updates for a research report")
    p_doc.add_argument("--topic", required=True, help="Research topic")
    p_doc.add_argument("--report", default="", help="Path to RESEARCH_REPORT.md")
    p_doc.add_argument("--workspace", default=".", help="Project workspace root")
    p_doc.add_argument("--out", default="", help="Optional output Markdown path for DOC_UPDATE_SUGGESTIONS.md")

    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.cmd == "plan":
        return cmd_plan(args)
    if args.cmd == "run":
        return cmd_run(args)
    if args.cmd == "compile":
        return cmd_compile(args)
    return cmd_doc_impact(args)


if __name__ == "__main__":
    sys.exit(main())
