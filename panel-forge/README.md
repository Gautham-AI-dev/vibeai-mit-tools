# PanelForge (`panel-forge` v1.0.0)

**Part of `vibeaitools.pro` — Shop 1: Free Developer Tools (`$0` Forever · MIT License)**

Multi-agent **Subject-Matter Expert Panel** research orchestrator and **Project Documentation Impact Advisor** for `Windows`, `macOS`, and `Linux`.

Built on the architecture of Google's open-source multi-agent research frameworks:
1. **[Google Agent Development Kit (`google/adk-python` + `adk-recipes` `deep-search`)](https://github.com/google/adk-python):** `SequentialAgent` → `ParallelAgent` (isolated concurrent specialist seats) → `LoopAgent` (iterative critic/refiner).
2. **[Google Research `PaperOrchestra` (`google-research/paper-orchestra`)](https://github.com/google-research/paper-orchestra):** Role-specialized research decomposition and `AgentReview` adversarial verification before synthesis.

---

## What Problem Does PanelForge Solve?

1. **Single-Agent Research Blind Spots:** Asking one AI prompt a hard architectural or scientific question produces anchored, single-perspective answers that miss critical edge cases. **PanelForge** dynamically builds a tailored **4-to-6 seat World-Class Subject-Matter Expert Panel** (always including a dedicated **Adversarial Red-Team & Assumption Critic Seat**) and runs each specialist on an isolated context board so seats cannot groupthink.
2. **Post-Research Documentation Drift:** Even great research reports quickly become orphan files while `README.md`, `ARCHITECTURE.md`, `PLAN.md`, `STATUS.md`, and `HANDOFF.md` stay stale. **PanelForge** performs a **100% read-only scan of your existing project `.md` documentation** and outputs **`DOC_UPDATE_SUGGESTIONS.md`**—pinpointing every existing file and section heading that should be updated *if* you accept the research report.

---

## Architecture Pipeline

```text
[User Research Topic + Requirements + Target Project Workspace]
                               │
                               ▼
  1. PanelComposer (`plan`) ──► Dynamically builds 4–6 Orthogonal Expert Seats
                                + Mandatory Adversarial Red-Team Critic (`PANEL_CHARTER.md`)
                               │
                               ▼
  2. ParallelAgent (`seats/`) ► Concurrent Isolated Specialist Execution (`adk` | `gemini` |
                                `openai` | `ollama` | Agent Subagents — zero groupthink!)
                               │
                               ▼
  3. LoopAgent `AgentReview` ─► Cross-examines contradictions, separates `[VERIFIED]` facts
                                from `[OPEN ASSUMPTION]`, writes `RESEARCH_REPORT.md` + SHA-256 receipt
                               │
                               ▼
  4. DocImpactAdvisor ────────► Read-only scan of workspace `.md` files (`0` bytes mutated!)
                                Emits `DOC_UPDATE_SUGGESTIONS.md` + `DOC_IMPACT_PLAN.json`
```

---

## 30-Second Quickstart (Zero External Dependencies Required)

### 1. Verify Clean-Extract Integrity (`10/10` Stdlib Tests, `0` Network Calls)
```bash
python -I -m unittest discover -s tests -v
```

### 2. Assemble an Expert Panel + Scan Your Repo Docs (`0` API Keys Needed)
```bash
python -I scripts/panel_forge.py plan \
  --topic "Evaluate SQLite WAL vs Cloudflare D1 for multi-agent state checkpoints" \
  --requirements "Must stay $0/mo on free tier and support Windows + Linux CLI" \
  --seats 4 \
  --workspace /path/to/your/repo \
  --out ./research-out
```

### 3. Run Live Parallel Research (Choose Any Runtime)
```bash
# Option A: Native Google Open-Source ADK (`pip install google-adk` + GEMINI_API_KEY)
python scripts/panel_forge.py run --engine adk --topic "..." --workspace . --out ./research-out

# Option B: Zero-SDK Python 3.10+ Stdlib Parallel Runner (Gemini / OpenAI / Local Ollama)
python -I scripts/panel_forge.py run --engine gemini --topic "..." --workspace . --out ./research-out
python -I scripts/panel_forge.py run --engine ollama --model qwen2.5-coder:3b --topic "..." --workspace . --out ./research-out

# Option C: Inside Claude Code / Codex / Antigravity / Cursor
# Drop SKILL.md into .agents/skills/panel-forge/ (or .claude/skills/panel-forge/) and ask:
# "Use panel-forge to convene an expert panel on <topic> and suggest doc updates."
```

---

## Output Artifacts (`./research-out/`)

| Artifact | Purpose |
| :--- | :--- |
| `PANEL_CHARTER.md` / `.json` | Delegated expert roster, non-overlap boundaries, search queries & subagent prompts |
| `seats/seat-1.md` .. `seat-N.md` | Individual isolated specialist memos (`Blackboard βr` pattern) |
| `RESEARCH_REPORT.md` | Synthesized report separating Verified Consensus, Blind Spots & Open Decisions |
| `DOC_UPDATE_SUGGESTIONS.md` | Ranked `HIGH`/`MEDIUM`/`LOW` list of existing project `.md` files & headings to update if accepted |
| `DOC_IMPACT_PLAN.json` | Machine-readable documentation update manifest (`auto_modified_existing_docs: false`) |
| `RESEARCH_RECEIPT.json` | Pinned SHA-256 cryptographic checksums of all generated research artifacts |

## PanelForge v1.1 — Deep Research Discipline & PaperOrchestra Pipeline
- **16-Line Deep Research Discipline (`scripts/deep_research_discipline.py`):** Enforces `3–5` parallel research angles, an `8–12` step cap, automatic stalled-subagent cancellation, and primary-source conflict highlighting.
- **PaperOrchestra 3-Stage Pipeline:** Deterministic `Outline -> Citation Verification -> Refinement` gate rejecting unverified claims (`https://` primary-source requirement).
