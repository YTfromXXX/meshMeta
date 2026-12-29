import datetime as dt
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
SEEN = []


class Fake(BaseHTTPRequestHandler):
    def do_POST(self):
        self.rfile.read(int(self.headers.get("Content-Length", "0")))
        SEEN.append({k.lower(): v for k, v in self.headers.items()})  # header names are case-insensitive
        raw = json.dumps({"code": "CURE-AAAA-BBBB-CCCC"}).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def log_message(self, *a):
        pass


class IssueScriptAccessHeaders(unittest.TestCase):
    def run_script(self, extra_env):
        srv = HTTPServer(("127.0.0.1", 0), Fake)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        until = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=3)).isoformat(timespec="seconds")
        with tempfile.TemporaryDirectory() as d:
            env = {k: v for k, v in os.environ.items() if not k.startswith("CF_ACCESS")}
            env["CURE_ADMIN_KEY"] = "a" * 40
            env.update(extra_env)
            proc = subprocess.run(
                [sys.executable, os.path.join(HERE, "issue_test_codes.py"), "--base-url",
                 f"http://127.0.0.1:{srv.server_address[1]}", "--count", "1", "--until", until,
                 "--out", os.path.join(d, "c.csv")], env=env, capture_output=True, text=True)
        srv.shutdown(); srv.server_close()
        return proc

    def test_access_service_token_headers_are_sent_when_configured(self):
        SEEN.clear()
        proc = self.run_script({"CF_ACCESS_CLIENT_ID": "id.access", "CF_ACCESS_CLIENT_SECRET": "s" * 40})
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(SEEN[0]["cf-access-client-id"], "id.access")
        self.assertEqual(SEEN[0]["cf-access-client-secret"], "s" * 40)
        self.assertNotIn("CURE-", proc.stdout)  # codes are never printed

    def test_no_access_headers_without_a_token(self):
        SEEN.clear()
        self.assertEqual(self.run_script({}).returncode, 0)
        self.assertNotIn("cf-access-client-id", SEEN[0])

    def test_half_a_token_is_refused_before_any_request(self):
        SEEN.clear()
        proc = self.run_script({"CF_ACCESS_CLIENT_ID": "only-the-id"})
        self.assertNotEqual(proc.returncode, 0)
        self.assertEqual(SEEN, [])


if __name__ == "__main__":
    unittest.main()
