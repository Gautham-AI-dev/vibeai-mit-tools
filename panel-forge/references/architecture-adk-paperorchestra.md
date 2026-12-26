# Architectural Provenance: Google Open-Source ADK + `PaperOrchestra`

`PanelForge` combines two open-source multi-agent patterns from Google into a lightweight, developer-first CLI and `SKILL.md` cartridge:

1. **Google Agent Development Kit (`google/adk-python` & `google/adk-recipes` `deep-search`):**
   - **`SequentialAgent`:** Enforces deterministic stage ordering (`Compose Panel` → `Parallel Specialist Research` → `Review & Synthesize` → `Scan Project Docs`).
   - **`ParallelAgent`:** Runs specialist `LlmAgent` instances concurrently, writing each specialist's findings into its own isolated session `output_key` (`seat_1_memo` .. `seat_n_memo`) so early outputs never bias later experts.
   - **`LoopAgent`:** Runs iterative draft-and-critique passes before emitting the final synthesis.

2. **Google Research `PaperOrchestra` (`google-research/paper-orchestra`) & `Blackboard` Isolation:**
   - Separates planning/outlining, primary-source literature grounding, synthesis, and **`AgentReview`** (adversarial simulated peer review that strips unsupported claims and highlights contradictions).

3. **VibeAI Read-Only Documentation Impact Gate:**
   - Scans existing project Markdown files without touching a single byte (`auto_modified_existing_docs: false`), classifying each file's role (`handoff_and_status_ledger`, `architecture_and_design_spec`, `product_and_market_requirements`, `security_and_verification_ledger`, `implementation_roadmap`, `developer_readme`) and matching affected `#`/`##`/`###` headings so accepted research immediately translates into clean project documentation updates.
