---
name: panel-forge
description: Assemble a delegated World-Class Subject-Matter Expert Panel based on Google's open-source ADK (`SequentialAgent` -> `ParallelAgent` -> `LoopAgent`) and `PaperOrchestra` (`AgentReview`) frameworks, execute parallel non-groupthink research, compile an evidence-backed report, and recommend exact existing project documentation updates if the report is accepted.
version: 1.0.0
license: MIT
---

# PanelForge (`panel-forge` v1.0.0) — Expert-Panel Deep Research & Doc-Impact Skill

Use this skill whenever the user asks to **research a complex topic deeply**, **convene a panel of domain experts**, **evaluate an architectural/scientific trade-off**, or **see which project docs should be updated after research**.

## Core Orchestration Protocol (Google ADK + `PaperOrchestra` Pattern)

Never answer complex multi-disciplinary research questions in a single monolithic LLM pass (which suffers from early anchoring and confirmation bias). Follow this 4-stage pipeline:

### Stage 1 — Dynamic Subject-Matter Expert Panel Composition (`SequentialAgent` Step 1)
Run `panel_forge.py plan` against the user's research question and active project workspace:
```bash
python -I scripts/panel_forge.py plan \
  --topic "<user research objective>" \
  --requirements "<constraints, stack, or evaluation criteria>" \
  --seats 4 \
  --workspace . \
  --out ./research-out
```
This inspects the topic, dynamically selects **orthogonal world-class specialist archetypes** plus a mandatory **Adversarial Red-Team & Assumption Critic Seat**, writes `PANEL_CHARTER.json` + `PANEL_CHARTER.md`, and performs an initial read-only index of existing workspace `.md` files.

### Stage 2 — Isolated Parallel Specialist Execution (`ParallelAgent` / Blackboard `βr`)
Execute each seat **independently in parallel** so specialists cannot groupthink:
- **Inside Coding Agents with Subagent Tools (Antigravity `invoke_subagent`, Claude Code `Task`, Codex):**
  Launch one parallel subagent per seat using the exact prompt in `research-out/PANEL_CHARTER.md` and write each returned memo to `research-out/seats/seat-<k>.md`.
- **Or Direct CLI Execution (`google-adk`, Gemini, OpenAI, or Offline Ollama):**
  ```bash
  # Google open-source ADK (`pip install google-adk` + GEMINI_API_KEY)
  python scripts/panel_forge.py run --engine adk --topic "..." --workspace . --out ./research-out

  # Zero-SDK Python 3.10+ stdlib parallel runner (Gemini / OpenAI / 100% local Ollama)
  python -I scripts/panel_forge.py run --engine ollama --model qwen2.5-coder:3b --topic "..." --workspace . --out ./research-out
  ```

### Stage 3 — `AgentReview` Cross-Examination & Report Compilation (`LoopAgent` Step 3)
Once `seats/seat-*.md` are populated (and optional executive synthesis written to `SYNTHESIS_OVERRIDE.md`), compile the verified package:
```bash
python -I scripts/panel_forge.py compile --session ./research-out --workspace .
```
Enforce strict epistemic separation inside `RESEARCH_REPORT.md`:
1. **Verified Consensus (`[VERIFIED]`):** Backed by primary sources, equations, or reproducible code bounds.
2. **Non-Obvious Blind Spots:** Contradictions or edge cases caught by cross-seat critique.
3. **Open Decisions (`[OPEN ASSUMPTION]`):** Choices requiring explicit founder/team sign-off.

### Stage 4 — Project Documentation Impact & Update Advisor (Human Acceptance Gate)
**CRITICAL RULE:** Never mutate existing project documentation (`README.md`, `STATUS.md`, `HANDOFF.md`, `ARCHITECTURE.md`, `PLAN.md`, `docs/*.md`) automatically before the user accepts the research conclusions!
- Present `research-out/RESEARCH_REPORT.md` alongside `research-out/DOC_UPDATE_SUGGESTIONS.md`.
- Explicitly list the **`HIGH`** and **`MEDIUM`** priority project docs flagged by `PanelForge`, which headings are affected, and offer to apply those doc updates once the user approves the report.

## PanelForge v1.1 — Deep Research Discipline & PaperOrchestra Pipeline
- **16-Line Deep Research Discipline (`scripts/deep_research_discipline.py`):** Enforces `3–5` parallel research angles, an `8–12` step cap, automatic stalled-subagent cancellation, and primary-source conflict highlighting.
- **PaperOrchestra 3-Stage Pipeline:** Deterministic `Outline -> Citation Verification -> Refinement` gate rejecting unverified claims (`https://` primary-source requirement).
