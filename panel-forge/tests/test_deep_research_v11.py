import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from deep_research_discipline import (
    ResearchAngle,
    enforce_research_discipline,
    run_paper_orchestra_pipeline,
)


class TestPanelForgeV11DeepResearch(unittest.TestCase):
    def test_rejects_angle_count_outside_3_to_5(self):
        with self.assertRaises(ValueError):
            enforce_research_discipline([ResearchAngle("a1", "q1"), ResearchAngle("a2", "q2")])

    def test_rejects_step_cap_outside_8_to_12(self):
        angles = [ResearchAngle(f"a{i}", f"q{i}") for i in range(3)]
        with self.assertRaises(ValueError):
            enforce_research_discipline(angles, step_cap=5)
        with self.assertRaises(ValueError):
            enforce_research_discipline(angles, step_cap=20)

    def test_auto_cancels_stalled_subagent_and_highlights_conflicts(self):
        angles = [
            ResearchAngle(
                "primary_spec",
                "Check NIST FIPS 205",
                elapsed_seconds=12.0,
                completed=True,
                claims=(("sig_bytes", "16224", "https://csrc.nist.gov/fips205"),),
            ),
            ResearchAngle(
                "secondary_blog",
                "Check third-party summary",
                elapsed_seconds=18.0,
                completed=True,
                claims=(("sig_bytes", "17088", "https://example.org/blog"),),
            ),
            ResearchAngle(
                "stalled_crawler",
                "Slow external archive",
                elapsed_seconds=90.0,
                completed=False,
            ),
        ]
        res = run_paper_orchestra_pipeline("SLH-DSA sizing", angles, step_cap=10, stall_timeout_seconds=45.0)
        self.assertEqual(res["cancelled_stalled_angles"], ["stalled_crawler"])
        self.assertEqual(len(res["conflicts"]), 1)
        self.assertEqual(res["conflicts"][0]["metric_key"], "sig_bytes")
        self.assertTrue(res["citation_gate_passed"])
        self.assertEqual(res["stages"], ["outline", "citation_verification", "refinement"])


if __name__ == "__main__":
    unittest.main()
