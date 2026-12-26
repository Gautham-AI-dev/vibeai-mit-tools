"""Google Agent Development Kit (`google-adk`) Multi-Agent Pipeline for PanelForge.

Implements Google's canonical open-source deep-research orchestration pattern
(`google/adk-python` + `google/adk-recipes` `deep-search` + `google-research/paper-orchestra`):

    SequentialAgent("PanelForgePipeline")
      ├── ParallelAgent("DelegatedSubjectExpertPanel")
      │     ├── LlmAgent("Seat_1_Specialist", tools=[google_search], output_key="seat_1")
      │     ├── LlmAgent("Seat_2_Specialist", tools=[google_search], output_key="seat_2")
      │     └── LlmAgent("Seat_N_AdversarialCritic", tools=[google_search], output_key="seat_n")
      └── LoopAgent("AgentReviewAndSynthesisLoop", max_iterations=2)
            ├── LlmAgent("ReportDraftCompiler", output_key="draft_report")
            └── LlmAgent("AdversarialPeerReviewer", output_key="final_report")

Safe to import in `python -I` stdlib-only environments: gracefully degrades when
`google-adk` is not installed (`pip install google-adk`).
"""

from __future__ import annotations

import asyncio
from typing import Any

try:
    from google.adk.agents import LlmAgent, LoopAgent, ParallelAgent, SequentialAgent  # type: ignore
    from google.adk.runners import InMemoryRunner  # type: ignore
    from google.adk.tools import google_search  # type: ignore
    from google.genai import types as genai_types  # type: ignore

    HAS_GOOGLE_ADK = True
except ImportError:
    LlmAgent = None  # type: ignore
    LoopAgent = None  # type: ignore
    ParallelAgent = None  # type: ignore
    SequentialAgent = None  # type: ignore
    InMemoryRunner = None  # type: ignore
    google_search = None  # type: ignore
    genai_types = None  # type: ignore
    HAS_GOOGLE_ADK = False


def build_adk_expert_panel_pipeline(
    topic: str,
    requirements: str,
    seats: list[dict[str, Any]],
    model: str = "gemini-2.5-flash",
) -> Any:
    """Constructs the `google-adk` Sequential -> Parallel -> Loop research pipeline."""
    if not HAS_GOOGLE_ADK:
        raise RuntimeError(
            "Google ADK (`google-adk`) is not installed in this Python environment. "
            "Install with `pip install google-adk` or run `panel_forge.py` with "
            "`--engine gemini`, `--engine openai`, `--engine ollama`, or `--engine blueprint`."
        )

    seat_agents = []
    seat_keys = []
    for idx, seat in enumerate(seats, start=1):
        out_key = f"seat_{idx}_memo"
        seat_keys.append((seat["seat_id"], out_key))
        safe_name = f"ExpertSeat_{idx}"
        instruction = (
            f"You are {seat['role_title']} ({seat['caliber_archetype']}).\n"
            f"Analytical Lens: {seat['domain_lens']}\n"
            f"Mandate: {seat['mandate']}\n"
            f"Boundary: {seat['non_overlap_boundary']}\n"
            "Use google_search to verify primary sources, concrete bounds, and failure modes. "
            "Tag claims explicitly as [VERIFIED] or [OPEN ASSUMPTION]."
        )
        seat_agents.append(
            LlmAgent(
                name=safe_name,
                model=model,
                instruction=instruction,
                tools=[google_search],
                output_key=out_key,
            )
        )

    parallel_panel = ParallelAgent(
        name="DelegatedSubjectExpertPanel",
        sub_agents=seat_agents,
    )

    state_refs = "\n\n".join(f"### {sid}\n{{{okey}}}" for sid, okey in seat_keys)
    drafter = LlmAgent(
        name="ReportDraftCompiler",
        model=model,
        instruction=(
            "Synthesize the independent specialist seat memos into a rigorous technical report "
            "covering: (1) Executive Verdict, (2) Verified Cross-Seat Consensus, "
            "(3) Non-Obvious Blind Spots & Contradictions, (4) Actionable Architecture Plan, "
            "and (5) Open Decisions.\n\n"
            f"Specialist Inputs:\n{state_refs}"
        ),
        output_key="draft_report",
    )

    reviewer = LlmAgent(
        name="AdversarialPeerReviewer",
        model=model,
        instruction=(
            "Apply Google Research PaperOrchestra `AgentReview` discipline to `{draft_report}`: "
            "remove any unsupported hype, preserve concrete mathematical/engineering bounds, "
            "and output the polished final synthesis."
        ),
        output_key="final_report",
    )

    review_loop = LoopAgent(
        name="AgentReviewAndSynthesisLoop",
        sub_agents=[drafter, reviewer],
        max_iterations=1,
    )

    return SequentialAgent(
        name="PanelForgeDeepResearchPipeline",
        sub_agents=[parallel_panel, review_loop],
    ), seat_keys


def run_adk_research_session(
    topic: str,
    requirements: str,
    seats: list[dict[str, Any]],
    model: str = "gemini-2.5-flash",
) -> tuple[dict[str, str], str]:
    """Executes the ADK pipeline in-memory and returns `(seat_memos, final_synthesis)`."""
    pipeline, seat_keys = build_adk_expert_panel_pipeline(topic, requirements, seats, model=model)

    async def _exec() -> tuple[dict[str, str], str]:
        runner = InMemoryRunner(agent=pipeline, app_name="panel_forge")
        session = await runner.session_service.create_session(app_name="panel_forge", user_id="local_researcher")
        prompt = f"Research Topic: {topic}\nRequirements: {requirements}".strip()
        msg = genai_types.Content(role="user", parts=[genai_types.Part.from_text(text=prompt)])
        async for _event in runner.run_async(user_id="local_researcher", session_id=session.id, new_message=msg):
            pass
        updated = await runner.session_service.get_session(
            app_name="panel_forge", user_id="local_researcher", session_id=session.id
        )
        state = dict(updated.state or {}) if updated else {}
        memos = {sid: str(state.get(okey, "")) for sid, okey in seat_keys}
        final_text = str(state.get("final_report") or state.get("draft_report") or "")
        return memos, final_text

    return asyncio.run(_exec())
