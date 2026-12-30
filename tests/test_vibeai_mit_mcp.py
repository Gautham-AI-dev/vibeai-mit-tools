import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import vibeai_mit_mcp


class TestVibeAiMitMcp(unittest.TestCase):
    def test_initialize_and_tools_list(self) -> None:
        init = vibeai_mit_mcp.handle_rpc(
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2024-11-05"}}
        )
        assert init is not None
        self.assertEqual(init["result"]["serverInfo"]["name"], "vibeai-mit-mcp")
        self.assertEqual(init["result"]["serverInfo"]["version"], "2.6.1")

        tlist = vibeai_mit_mcp.handle_rpc({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        assert tlist is not None
        names = [t["name"] for t in tlist["result"]["tools"]]
        self.assertEqual(
            names,
            [
                "discover_local_mcp_configs",
                "simulate_kv_cache_policy",
                "audit_repo_manifest_hygiene",
                "render_agent_handoff_packet",
                "plan_expert_research_panel",
            ],
        )

        for tool in tlist["result"]["tools"]:
            ann = tool.get("annotations", {})
            self.assertIs(ann.get("readOnlyHint"), True, f"{tool['name']} missing readOnlyHint=True")
            self.assertIs(ann.get("destructiveHint"), False, f"{tool['name']} missing destructiveHint=False")
            self.assertIs(ann.get("idempotentHint"), True, f"{tool['name']} missing idempotentHint=True")
            self.assertIs(ann.get("openWorldHint"), False, f"{tool['name']} missing openWorldHint=False")

    def test_all_five_tools_execute_cleanly(self) -> None:
        # 1. KV cache simulator verifies naive sliding window costs more than hysteretic ContextPress
        r_kv = vibeai_mit_mcp.handle_rpc(
            {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "simulate_kv_cache_policy", "arguments": {"turns": 28}}}
        )
        assert r_kv is not None and not r_kv["result"]["isError"]
        kv_data = json.loads(r_kv["result"]["content"][0]["text"])
        self.assertGreater(
            kv_data["hysteretic_contextpress"]["effective_cost_savings_vs_raw_pct"],
            kv_data["naive_sliding_window"]["effective_cost_savings_vs_raw_pct"],
        )

        # 2. MCP config discovery (zero secret echo)
        r_disc = vibeai_mit_mcp.handle_rpc(
            {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "discover_local_mcp_configs", "arguments": {"workspace_path": "."}}}
        )
        assert r_disc is not None and not r_disc["result"]["isError"]
        disc_data = json.loads(r_disc["result"]["content"][0]["text"])
        self.assertTrue(disc_data["zero_secret_echo"])

        # 3. Repo manifest hygiene audit
        r_man = vibeai_mit_mcp.handle_rpc(
            {"jsonrpc": "2.0", "id": 5, "method": "tools/call", "params": {"name": "audit_repo_manifest_hygiene", "arguments": {"workspace_path": ".", "max_files": 25}}}
        )
        assert r_man is not None and not r_man["result"]["isError"]
        man_data = json.loads(r_man["result"]["content"][0]["text"])
        self.assertEqual(man_data["status"], "PASS")

        # 4. 5-field handoff packet
        r_rel = vibeai_mit_mcp.handle_rpc(
            {
                "jsonrpc": "2.0",
                "id": 6,
                "method": "tools/call",
                "params": {
                    "name": "render_agent_handoff_packet",
                    "arguments": {
                        "project": "demo-api",
                        "goal": "Ship webhook verifier",
                        "verified_checks": "18/18 PASS",
                        "next_step": "Deploy production Worker",
                    },
                },
            }
        )
        assert r_rel is not None and not r_rel["result"]["isError"]
        rel_data = json.loads(r_rel["result"]["content"][0]["text"])
        self.assertEqual(rel_data["contract_fields"], 5)

        # 5. Expert research panel & doc-impact planner
        r_pf = vibeai_mit_mcp.handle_rpc(
            {
                "jsonrpc": "2.0",
                "id": 7,
                "method": "tools/call",
                "params": {"name": "plan_expert_research_panel", "arguments": {"topic": "KV cache prefix hysteresis", "workspace_path": "."}},
            }
        )
        assert r_pf is not None and not r_pf["result"]["isError"]
        pf_data = json.loads(r_pf["result"]["content"][0]["text"])
        self.assertFalse(pf_data["auto_modified_existing_docs"])
        self.assertIn("README.md", pf_data["suggested_docs_to_review_if_accepted"])


if __name__ == "__main__":
    unittest.main()
