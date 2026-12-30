import http.server
import json
import os
import sys
import threading
import unittest
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import contextpress_proxy as cp


class TestContextPressProxy(unittest.TestCase):
    def test_hysteretic_compactor_preserves_anthropic_tool_pairs_and_spec(self):
        big_dump = "log line ok\nCRITICAL: must verify signature\n" * 180
        body = {
            "messages": [
                {"role": "user", "content": "IMMUTABLE_SPEC_TURN_1"},
                {"role": "assistant", "content": "ACK_TURN_1"},
                {
                    "role": "assistant",
                    "content": [{"type": "tool_use", "id": "tu_1", "name": "bash", "input": {"cmd": "pytest"}}],
                },
                {
                    "role": "user",
                    "content": [{"type": "tool_result", "tool_use_id": "tu_1", "content": big_dump}],
                },
                {"role": "assistant", "content": "Recent reply"},
                {"role": "user", "content": "Final prompt"},
            ]
        }
        # Below high_watermark -> untouched
        same, rep0 = cp.compact_body_hysteretic(body, high_watermark=50000, low_watermark=30000, keep_recent=2)
        self.assertFalse(rep0["compacted"])
        self.assertEqual(same, body)

        # Above high_watermark -> compacted, spec & tool pairs intact
        out, rep1 = cp.compact_body_hysteretic(body, high_watermark=1200, low_watermark=700, keep_recent=2)
        self.assertTrue(rep1["compacted"])
        self.assertTrue(rep1["tool_pairs_valid"])
        self.assertLess(rep1["after_tokens"], rep1["before_tokens"])
        self.assertEqual(out["messages"][0]["content"], "IMMUTABLE_SPEC_TURN_1")

    def test_end_to_end_http_proxy_compaction_and_secret_masking(self):
        received = {}

        class MockUpstream(http.server.BaseHTTPRequestHandler):
            def log_message(self, fmt, *args):
                return

            def do_POST(self):
                n = int(self.headers.get("Content-Length", "0"))
                raw = self.rfile.read(n).decode("utf-8")
                received["path"] = self.path
                received["raw"] = raw
                received["json"] = json.loads(raw)
                resp = json.dumps({"id": "msg_ok", "count": len(received["json"]["messages"])}).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(resp)))
                self.end_headers()
                self.wfile.write(resp)

        up_srv = http.server.HTTPServer(("127.0.0.1", 0), MockUpstream)
        up_port = up_srv.server_address[1]
        up_thread = threading.Thread(target=up_srv.serve_forever, daemon=True)
        up_thread.start()

        cfg = cp.ProxyConfig(
            anthropic_upstream=f"http://127.0.0.1:{up_port}",
            high_watermark=500,
            low_watermark=300,
            keep_recent=2,
            cloak_egress=True,
        )
        px_srv = cp.create_server("127.0.0.1", 0, cfg)
        px_port = px_srv.server_address[1]
        px_thread = threading.Thread(target=px_srv.serve_forever, daemon=True)
        px_thread.start()

        try:
            noise = "verbose trace output " * 140
            fake_secret = "sk" + "_live_" + ("Ab12" * 6) + "Z"
            payload = json.dumps(
                {
                    "model": "claude-sonnet-4-5",
                    "messages": [
                        {"role": "user", "content": f"Deploy with key {fake_secret}"},
                        {"role": "assistant", "content": "Ack."},
                        {"role": "assistant", "content": noise},
                        {"role": "user", "content": noise},
                        {"role": "assistant", "content": "Tail 1"},
                        {"role": "user", "content": "Tail 2"},
                    ],
                }
            ).encode("utf-8")
            req = urllib.request.Request(
                f"http://127.0.0.1:{px_port}/v1/messages",
                data=payload,
                method="POST",
                headers={"Content-Type": "application/json", "X-VibeCloak": "on"},
            )
            with urllib.request.urlopen(req, timeout=10) as resp:
                self.assertEqual(resp.status, 200)
                self.assertEqual(resp.headers.get("X-ContextPress-Compacted"), "true")
                self.assertEqual(resp.headers.get("X-VibeCloak-Redactions"), "1")
                data = json.loads(resp.read().decode("utf-8"))
                self.assertLess(data["count"], 6)
            self.assertNotIn(fake_secret, received["raw"])
            self.assertIn("[REDACTED_SECRET_01]", received["raw"])
        finally:
            px_srv.shutdown()
            px_srv.server_close()
            up_srv.shutdown()
            up_srv.server_close()


if __name__ == "__main__":
    unittest.main()
