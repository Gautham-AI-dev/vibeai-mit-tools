"""Isolated clean-extract test suite for PanelForge v1.0.0 (`python -I -m unittest`)."""

from __future__ import annotations

import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT))

import panel_forge  # noqa: E402
from adk_pipeline import agent as adk_agent  # noqa: E402


class TestPanelForge(unittest.TestCase):
    def test_01_crypto_topic_selects_crypto_and_adversarial_critic(self) -> None:
        seats = panel_forge.compose_expert_panel(
            topic="Evaluate post-quantum ML-KEM-768 and SLH-DSA lattice signature agility",
            requirements="Check NIST FIPS 203/204/205 concrete security bounds and Z3 formal proofs",
            num_seats=4,
        )
        self.assertEqual(len(seats), 4)
        titles = [s.role_title for s in seats]
        self.assertTrue(any("Cryptographic" in t for t in titles))
        self.assertTrue(any("Formal Verification" in t for t in titles))
        self.assertIn("Adversarial Red-Team", titles[-1])

    def test_02_ui_commerce_topic_adapts_panel_roles(self) -> None:
        seats = panel_forge.compose_expert_panel(
            topic="Redesign Astro developer storefront UX and Dodo Payments checkout conversion",
            requirements="Sub-second LCP mobile responsive layout and VAT/GST pricing clarity",
            num_seats=5,
        )
        self.assertEqual(len(seats), 5)
        titles = " | ".join(s.role_title for s in seats)
        self.assertIn("Developer-Experience", titles)
        self.assertIn("Commercial Strategy", titles)
        self.assertIn("Adversarial Red-Team", seats[-1].role_title)

    def test_03_seat_count_clamped_safely(self) -> None:
        self.assertEqual(len(panel_forge.compose_expert_panel("Test topic", num_seats=1)), 3)
        self.assertEqual(len(panel_forge.compose_expert_panel("Test topic", num_seats=99)), 6)

    def test_04_isolated_seat_prompts_enforce_epistemic_tags(self) -> None:
        seats = panel_forge.compose_expert_panel("Rust WebAssembly edge worker memory limits", num_seats=4)
        prompt = panel_forge.build_seat_prompt("Rust WebAssembly edge worker memory limits", "128MB cap", seats[0])
        self.assertIn("[VERIFIED]", prompt)
        self.assertIn("[OPEN ASSUMPTION]", prompt)
        self.assertIn("Non-Overlap / Anti-Groupthink Boundary", prompt)

    def test_05_doc_impact_scanner_ranks_docs_and_never_mutates_workspace(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            (ws / "docs").mkdir()
            (ws / "node_modules" / "pkg").mkdir(parents=True)

            arch_txt = "# System Architecture\n\n## Cloudflare Workers & D1 Quota\nUses D1 SQLite tables and Turnstile.\n"
            status_txt = "# Project Status\n\n## Active Milestones\nDeployed Turnstile and Worker v8.\n"
            unrelated_txt = "# Cooking Recipes\n\n## Pasta\nBoil water for ten minutes.\n"
            ignored_txt = "# Ignored Node Module\nCloudflare Workers D1 Turnstile.\n"

            (ws / "docs" / "ARCHITECTURE.md").write_text(arch_txt, encoding="utf-8")
            (ws / "STATUS.md").write_text(status_txt, encoding="utf-8")
            (ws / "docs" / "UNRELATED.md").write_text(unrelated_txt, encoding="utf-8")
            (ws / "node_modules" / "pkg" / "README.md").write_text(ignored_txt, encoding="utf-8")

            before_hashes = {
                p.relative_to(ws).as_posix(): panel_forge.sha256_bytes(p.read_bytes())
                for p in ws.rglob("*.md")
            }

            impacts = panel_forge.scan_workspace_doc_impacts(
                workspace_dir=ws,
                topic="Cloudflare Workers D1 quota and Turnstile rate limiting",
                report_text="[VERIFIED] D1 atomic nonces and Turnstile siteverify protect Workers.",
            )

            after_hashes = {
                p.relative_to(ws).as_posix(): panel_forge.sha256_bytes(p.read_bytes())
                for p in ws.rglob("*.md")
            }
            self.assertEqual(before_hashes, after_hashes, "Workspace files must NEVER be mutated during scan!")

            rel_paths = [i.relative_path for i in impacts]
            self.assertIn("docs/ARCHITECTURE.md", rel_paths)
            self.assertIn("STATUS.md", rel_paths)
            self.assertNotIn("node_modules/pkg/README.md", rel_paths)
            self.assertNotIn("docs/UNRELATED.md", rel_paths)

            arch_entry = next(i for i in impacts if i.relative_path == "docs/ARCHITECTURE.md")
            self.assertEqual(arch_entry.priority, "HIGH")
            self.assertTrue(any("Cloudflare Workers" in h for h in arch_entry.affected_headings))

    def test_06_plan_and_compile_end_to_end_cli_workflow(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp) / "project"
            out = Path(tmp) / "out"
            ws.mkdir()
            (ws / "README.md").write_text("# My Agent Repo\n\n## MCP Context Compression\nToken budget details.\n", encoding="utf-8")
            (ws / "HANDOFF.md").write_text("# Handoff\n\n## Current State\nContext compression active.\n", encoding="utf-8")

            rc_plan = panel_forge.main([
                "plan",
                "--topic", "Submodular MCP context compression for 4GB local models",
                "--requirements", "Zero cloud calls",
                "--seats", "4",
                "--workspace", str(ws),
                "--out", str(out),
            ])
            self.assertEqual(rc_plan, 0)
            self.assertTrue((out / "PANEL_CHARTER.json").exists())
            self.assertTrue((out / "PANEL_CHARTER.md").exists())

            # Simulate parallel subagents writing isolated memos
            (out / "seats" / "seat-1.md").write_text(
                "# Seat 1\n- [VERIFIED] Greedy submodular selection achieves (1 - 1/e) coverage in <1 ms (https://arxiv.org/abs/2604.05018).\n",
                encoding="utf-8",
            )
            (out / "seats" / "seat-4.md").write_text(
                "# Seat 4 Critic\n- [OPEN ASSUMPTION] Unstructured prose reversals need explicit tombstones.\n",
                encoding="utf-8",
            )

            rc_comp = panel_forge.main([
                "compile",
                "--session", str(out),
                "--workspace", str(ws),
            ])
            self.assertEqual(rc_comp, 0)

            report_txt = (out / "RESEARCH_REPORT.md").read_text(encoding="utf-8")
            doc_sug_txt = (out / "DOC_UPDATE_SUGGESTIONS.md").read_text(encoding="utf-8")
            receipt = json.loads((out / "RESEARCH_RECEIPT.json").read_text(encoding="utf-8"))
            doc_plan = json.loads((out / "DOC_IMPACT_PLAN.json").read_text(encoding="utf-8"))

            self.assertIn("(1 - 1/e)", report_txt)
            self.assertIn("https://arxiv.org/abs/2604.05018", report_txt)
            self.assertIn("Unstructured prose reversals", report_txt)
            self.assertIn("README.md", doc_sug_txt)
            self.assertIn("HANDOFF.md", doc_sug_txt)
            self.assertFalse(doc_plan["auto_modified_existing_docs"])
            self.assertEqual(
                receipt["artifacts"]["RESEARCH_REPORT.md"],
                panel_forge.sha256_bytes((out / "RESEARCH_REPORT.md").read_bytes()),
            )

    def test_07_run_blueprint_engine_succeeds_offline(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "bp"
            rc = panel_forge.main([
                "run",
                "--engine", "blueprint",
                "--topic", "Zero-dependency CLI packaging across Windows macOS Linux",
                "--workspace", tmp,
                "--out", str(out),
            ])
            self.assertEqual(rc, 0)
            self.assertTrue((out / "RESEARCH_RECEIPT.json").exists())

    def test_08_adk_module_graceful_import_without_sdk(self) -> None:
        self.assertIsInstance(adk_agent.HAS_GOOGLE_ADK, bool)
        if not adk_agent.HAS_GOOGLE_ADK:
            with self.assertRaises(RuntimeError) as ctx:
                adk_agent.build_adk_expert_panel_pipeline("Test", "", [])
            self.assertIn("google-adk", str(ctx.exception))

    def test_09_doc_impact_standalone_cli_command(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            (ws / "PLAN.md").write_text("# Master Plan\n\n## Payment Webhook Security\nDodo HMAC verification.\n", encoding="utf-8")
            out_md = ws / "suggestions.md"
            rc = panel_forge.main([
                "doc-impact",
                "--topic", "Dodo payment webhook HMAC replay protection",
                "--workspace", str(ws),
                "--out", str(out_md),
            ])
            self.assertEqual(rc, 0)
            self.assertIn("PLAN.md", out_md.read_text(encoding="utf-8"))

    def test_10_zero_local_paths_or_secrets_in_package(self) -> None:
        forbidden = ("C:\\Users\\", "/Users/", "sk_live_", "AIzaSy", "ghp_")
        for p in ROOT.rglob("*"):
            if p.is_file() and p.suffix in {".py", ".md", ".json"} and "__pycache__" not in p.parts:
                if p.name == "test_panel_forge.py":
                    continue
                content = p.read_text(encoding="utf-8", errors="replace")
                for pat in forbidden:
                    self.assertNotIn(pat, content, f"Forbidden leak pattern {pat!r} found in {p}")


if __name__ == "__main__":
    unittest.main()
