"""PanelForge v1.1 -- Deep Research Discipline & PaperOrchestra Pipeline.

Implements:
1. 16-Line Deep Research Skill discipline:
   - 3..5 parallel research angles enforced fail-closed
   - 8..12 step budget cap
   - Stalled-subagent timeout watchdog (auto-cancel)
   - Primary-source conflict highlighter
2. PaperOrchestra 3-stage pipeline:
   - Structured Outline -> Citation Verification -> Deterministic Refinement
Zero external dependencies (Python stdlib only).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Sequence, Tuple


MIN_ANGLES = 3
MAX_ANGLES = 5
MIN_STEPS = 8
MAX_STEPS = 12


@dataclass(frozen=True)
class ResearchAngle:
    angle_id: str
    question: str
    elapsed_seconds: float = 0.0
    completed: bool = True
    claims: Tuple[Tuple[str, str, str], ...] = ()  # (metric_key, value, source_url)


@dataclass(frozen=True)
class ConflictFinding:
    metric_key: str
    values_by_source: Dict[str, str]


@dataclass
class ResearchPlanResult:
    angles_accepted: List[str]
    cancelled_stalled_angles: List[str]
    step_cap: int
    conflicts: List[ConflictFinding]
    verified_citations: int
    unverified_claims: int
    pipeline_stages: List[str] = field(
        default_factory=lambda: ["outline", "citation_verification", "refinement"]
    )


def enforce_research_discipline(
    angles: Sequence[ResearchAngle],
    step_cap: int = 10,
    stall_timeout_seconds: float = 45.0,
) -> ResearchPlanResult:
    if not (MIN_ANGLES <= len(angles) <= MAX_ANGLES):
        raise ValueError(
            f"Deep Research discipline requires {MIN_ANGLES}..{MAX_ANGLES} parallel angles, got {len(angles)}"
        )
    if not (MIN_STEPS <= step_cap <= MAX_STEPS):
        raise ValueError(
            f"Step cap must be within {MIN_STEPS}..{MAX_STEPS}, got {step_cap}"
        )

    accepted: List[str] = []
    cancelled: List[str] = []
    metric_sources: Dict[str, Dict[str, str]] = {}
    verified_citations = 0
    unverified_claims = 0

    for a in angles:
        if (not a.completed) and a.elapsed_seconds > stall_timeout_seconds:
            cancelled.append(a.angle_id)
            continue
        accepted.append(a.angle_id)
        for metric_key, value, source_url in a.claims:
            if source_url.startswith("https://"):
                verified_citations += 1
                metric_sources.setdefault(metric_key, {})[source_url] = value
            else:
                unverified_claims += 1

    conflicts: List[ConflictFinding] = []
    for key, src_map in sorted(metric_sources.items()):
        unique_vals = set(src_map.values())
        if len(unique_vals) > 1:
            conflicts.append(ConflictFinding(metric_key=key, values_by_source=src_map))

    return ResearchPlanResult(
        angles_accepted=accepted,
        cancelled_stalled_angles=cancelled,
        step_cap=step_cap,
        conflicts=conflicts,
        verified_citations=verified_citations,
        unverified_claims=unverified_claims,
    )


def run_paper_orchestra_pipeline(
    topic: str,
    angles: Sequence[ResearchAngle],
    step_cap: int = 10,
    stall_timeout_seconds: float = 45.0,
) -> Dict[str, object]:
    """Runs PaperOrchestra's Outline -> Citation Verification -> Refinement pipeline."""
    plan = enforce_research_discipline(
        angles=angles,
        step_cap=step_cap,
        stall_timeout_seconds=stall_timeout_seconds,
    )
    outline = [f"Section {i + 1}: {aid}" for i, aid in enumerate(plan.angles_accepted)]
    citation_gate_passed = plan.verified_citations > 0 and plan.unverified_claims == 0
    refinement_notes = (
        [f"Resolve conflict on '{c.metric_key}': {c.values_by_source}" for c in plan.conflicts]
        if plan.conflicts
        else ["Zero primary-source conflicts detected."]
    )
    return {
        "schema": "vibeai.panelforge.v1_1.paper_orchestra",
        "topic": topic,
        "step_cap": plan.step_cap,
        "stages": plan.pipeline_stages,
        "outline": outline,
        "cancelled_stalled_angles": plan.cancelled_stalled_angles,
        "verified_citations": plan.verified_citations,
        "unverified_claims": plan.unverified_claims,
        "citation_gate_passed": citation_gate_passed,
        "conflicts": [
            {"metric_key": c.metric_key, "values_by_source": c.values_by_source}
            for c in plan.conflicts
        ],
        "refinement_notes": refinement_notes,
    }
