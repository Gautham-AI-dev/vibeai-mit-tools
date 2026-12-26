# Verification Evidence Card — PanelForge (`panel-forge` v1.0.0)

- **Storefront:** `vibeaitools.pro` — Shop 1: Free Tools (`$0` MIT)
- **Version:** `1.0.0`
- **Architecture Lineage:** Google Agent Development Kit (`google/adk-python` `SequentialAgent` -> `ParallelAgent` -> `LoopAgent` `deep-search` topology) + Google Research `PaperOrchestra` (`AgentReview` & isolated Blackboard pattern)
- **Clean-Extract Verification:** `VERIFIED_CLEAN_EXTRACT` — **10/10** isolated `python -I -m unittest` assertions passed (including panel orthogonality, mandatory adversarial critic seat, read-only workspace documentation impact advisor, offline ADK module import safety, and zero-leakage package scan)
- **Verification Command:** `python -I -m unittest discover -s tests -v`
- **Technical Stack:** Python 3.10+ (100% Standard Library core CLI, zero mandatory pip dependencies; optional drop-in `google-adk` pipeline in `adk_pipeline/agent.py`)
- **Documentation Safety Gate:** `auto_modified_existing_docs: false` (strictly read-only workspace scanner emitting `DOC_UPDATE_SUGGESTIONS.md` + `DOC_IMPACT_PLAN.json` gated behind human report acceptance)
- **Zero-Leakage Gate:** `PASSED` (0 local paths, 0 credentials, deterministic reproducible ZIP build)

See `SHA256SUMS` for exact per-file SHA-256 checksums.
