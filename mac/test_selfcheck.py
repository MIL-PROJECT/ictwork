"""Offline diagnostics contract. No live DB, network, credentials or running application needed."""
import contextlib
import io
import json
from pathlib import Path
import runpy
import unittest
from unittest.mock import patch


diagnose = runpy.run_path(str(Path(__file__).with_name("selfcheck.py")))["diagnose"]


class SelfcheckTest(unittest.TestCase):
    def exercise(self, case="normal"):
        calls = []
        test = self
        runtime = {"web": {"port": 40001}, "ollama": {"port": 40002}}

        class Connection:
            def __init__(self, host, port, timeout):
                test.assertEqual(host, "127.0.0.1")
                self.port = port
                self.status = 200
                self.headers = []

            def request(self, method, path, body, headers):
                calls.append(path)
                test.assertEqual(self.port, 40002 if path in ("/api/tags", "/api/embed") else 40001)
                if self.port == 40002:
                    test.assertNotIn("Cookie", headers)
                    test.assertNotIn("X-XSRF-TOKEN", headers)
                if path == "/signin":
                    self.headers = [("Set-Cookie", "XSRF-TOKEN=initial; Path=/")]
                    self.body = (b'<script src="/assets/index-123.js"></script>'
                                 b'<link href="/assets/index-abc.css"><div id="root"></div>')
                elif path.startswith("/assets/"):
                    self.body = b"<html>" * 100 if case == "brokenUI" else b"asset" * 100
                elif path == "/api/tags":
                    self.body = {"models": [{"name": "qwen2.5:3b"}, {"name": "bge-m3:latest"}]}
                elif path == "/api/embed":
                    test.assertEqual(json.loads(body)["model"], "bge-m3")
                    self.body = {"embeddings": [[0.2] * (512 if case == "badEmbedding" else 1024)]}
                elif path == "/api/auth/login":
                    test.assertEqual(headers["X-XSRF-TOKEN"], "initial")
                    self.headers = [("Set-Cookie", "JSESSIONID=PRIVATE_COOKIE; HttpOnly"),
                                    ("Set-Cookie", "XSRF-TOKEN=; Max-Age=0")]
                    self.body = {}
                elif path == "/api/me":
                    self.headers = [("Set-Cookie", "XSRF-TOKEN=rotated; Path=/")]
                    self.body = {"loginId": "bn1-co1-admin", "displayName": "PRIVATE_NAME"}
                elif path == "/api/ai/plus/agent":
                    test.assertEqual(json.loads(body)["provider"], "OLLAMA")
                    test.assertEqual(headers["X-XSRF-TOKEN"], "rotated")
                    test.assertIn("JSESSIONID=PRIVATE_COOKIE", headers["Cookie"])
                    if case == "timeout":
                        raise TimeoutError("PRIVATE_EXCEPTION")
                    detail = "PRIVATE_BODY 84건 52건 32건"
                    self.body = {"mode": "DOCUMENT", "provider": "LOCAL" if case == "fallback" else "OLLAMA",
                                 "model": "qwen2.5:3b", "draft": detail + " [1]",
                                 "sources": [{"title": "프린터 현황", "href": "/department/docs?file=123",
                                              "detail": "184건 52건 32건" if case == "mismatch" else detail}]}
                elif path == "/api/auth/logout":
                    self.status, self.body = 204, b""
                else:
                    test.fail("unexpected request")

            def getresponse(self):
                return self

            def getheaders(self):
                return self.headers

            def read(self, _):
                return self.body if isinstance(self.body, bytes) else json.dumps(self.body).encode()

            def close(self):
                pass

        def query(sql):
            self.assertTrue(sql.startswith("SELECT "))
            if "account" in sql:
                return "0" if case == "changed" else "1"
            if "ai_chunk" in sql:
                self.assertIn("=4096", sql)
                return "0\t0\t1" if case == "legacy" else "1\t0\t0"
            return "ictwork\t1"

        console = io.StringIO()
        with patch("http.client.HTTPConnection", Connection), contextlib.redirect_stdout(console):
            result = diagnose(runtime, lambda _: True, query, "qwen2.5:3b", "bge-m3", "mock")
        self.assertNotRegex(json.dumps(result) + console.getvalue(), "PRIVATE_|JSESSIONID|bn1-co1-admin|/department/")
        self.assertEqual(result["ok"], case == "normal")
        return {row["test"]: row["status"] for row in result["checks"]}, calls

    def test_full_local_check(self):
        status, calls = self.exercise()
        self.assertEqual(set(status.values()), {"PASS"})
        self.assertEqual(calls[-1], "/api/auth/logout")

    def test_failure_and_abstention(self):
        for case, key in [("brokenUI", "ui"), ("changed", "demo"), ("legacy", "index"),
                          ("badEmbedding", "embed"), ("fallback", "generation"),
                          ("mismatch", "citation"), ("timeout", "agent")]:
            with self.subTest(case=case):
                status, calls = self.exercise(case)
                self.assertEqual(status[key], "FAIL")
                if case in ("changed", "brokenUI"):
                    self.assertNotIn("/api/auth/login", calls)
                else:
                    self.assertEqual(calls[-1], "/api/auth/logout")
                if case == "fallback":
                    self.assertEqual(status["citation"], "PASS")


if __name__ == "__main__":
    unittest.main()
