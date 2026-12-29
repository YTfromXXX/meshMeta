import json
import os
import tempfile
import threading
import unittest
import urllib.error
import urllib.request

import invite_server as s

ADMIN = b"a" * 32


class InviteFlow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.TemporaryDirectory()
        cls.srv, cls.store = s.build_server(
            "127.0.0.1", 0, os.path.join(cls.dir.name, "t.db"), b"p" * 32, b"k" * 32, ADMIN)
        cls.base = f"http://127.0.0.1:{cls.srv.server_address[1]}"
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()
        cls.dir.cleanup()

    def setUp(self):
        self.srv.limiter.hits.clear()  # each test starts with a fresh rate-limit budget

    def call(self, method, path, body=None, headers=None):
        req = urllib.request.Request(self.base + path, method=method,
                                     data=json.dumps(body).encode() if body is not None else None,
                                     headers={"Content-Type": "application/json", **(headers or {})})
        try:
            with urllib.request.urlopen(req) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())

    def issue(self, **kw):
        return self.call("POST", "/admin/issue", kw, {"X-Admin-Key": ADMIN.decode()})[1]["code"]

    def redeem(self, code, **kw):
        body = {"code": code, "install_id": "install-1", "consent": {"terms": True, "version": s.CONSENT_VERSION}}
        body.update(kw)
        return self.call("POST", "/redeem", body)

    def test_test_page_is_served_with_strict_headers(self):
        for path, needle in [("/?lang=en", b"<html"), ("/app.js", b"CONSENT_VERSION"), ("/style.css", b"--bg")]:
            with urllib.request.urlopen(self.base + path) as r:
                self.assertEqual(r.status, 200)
                self.assertIn(needle, r.read())
                self.assertIn("default-src 'none'", r.headers["Content-Security-Policy"])
                self.assertEqual(r.headers["X-Content-Type-Options"], "nosniff")
                self.assertNotIn("Set-Cookie", r.headers)  # the page must never set a cookie

    def test_only_the_fixed_page_files_are_served(self):
        for path in ["/../server/invite_server.py", "/%2e%2e/server/invite_server.py", "/etc/passwd",
                     "/invites.sqlite3", "/app.js/", "/web/app.js", "/test_invite_server.py"]:
            self.assertEqual(self.call("GET", path)[0], 404, path)

    def test_issue_requires_admin_key(self):
        self.assertEqual(self.call("POST", "/admin/issue", {}, {"X-Admin-Key": "x"})[0], 401)

    def test_happy_path_and_single_use(self):
        code = self.issue()
        st, out = self.redeem(code)
        self.assertEqual(st, 200)
        st, me = self.call("GET", "/me", headers={"Authorization": "Bearer " + out["token"]})
        self.assertEqual((st, me["user_id"]), (200, out["user_id"]))
        self.assertEqual(self.redeem(code)[0], 400)  # second use fails

    def test_consent_required_and_code_not_burned(self):
        code = self.issue()
        st, out = self.call("POST", "/redeem", {"code": code, "install_id": "i",
                                                  "consent": {"terms": False}})
        self.assertEqual((st, out["error"]), (400, "consent_required"))
        self.assertEqual(self.redeem(code)[0], 200)

    def test_me_hands_out_a_fresh_working_token(self):
        tok = self.redeem(self.issue())[1]["token"]
        st, me = self.call("GET", "/me", headers={"Authorization": "Bearer " + tok})
        self.assertEqual(st, 200)
        st2, me2 = self.call("GET", "/me", headers={"Authorization": "Bearer " + me["token"]})
        self.assertEqual((st2, me2["user_id"]), (200, me["user_id"]))

    def test_outdated_consent_version_is_refused_without_burning_code(self):
        code = self.issue()
        st, out = self.redeem(code, consent={"terms": True, "version": 0})
        self.assertEqual((st, out["error"]), (400, "consent_outdated"))
        self.assertEqual(self.redeem(code)[0], 200)

    def test_delete_account(self):
        code = self.issue()
        tok = self.redeem(code)[1]["token"]
        auth = {"Authorization": "Bearer " + tok}
        uid = self.call("GET", "/me", headers=auth)[1]["user_id"]
        self.assertEqual(self.call("DELETE", "/me", headers=auth)[0], 200)
        self.assertEqual(self.store.db.execute(
            "SELECT COUNT(*) FROM users WHERE user_id=?", (uid,)).fetchone()[0], 0)
        self.assertEqual(self.call("GET", "/me", headers=auth)[0], 401)  # a deleted account is no longer logged in
        self.assertEqual(self.redeem(code)[0], 400)  # the used code never comes back to life
        self.assertEqual(self.call("DELETE", "/me")[0], 401)

    def test_age_gate(self):
        code = self.issue(age_gate=True)
        self.assertEqual(self.redeem(code)[0], 400)
        self.assertEqual(self.redeem(code, age_confirmed=True)[0], 200)

    def test_expiry(self):
        code = self.issue()
        self.store.db.execute("UPDATE invites SET expires_at=1")
        self.assertEqual(self.redeem(code)[0], 400)

    def test_garbage_and_tampered_token(self):
        self.assertEqual(self.redeem("nope")[0], 400)
        code = self.issue()
        tok = self.redeem(code)[1]["token"]
        bad = tok[:-2] + ("AA" if not tok.endswith("AA") else "BB")
        self.assertEqual(self.call("GET", "/me", headers={"Authorization": "Bearer " + bad})[0], 401)

    def test_rate_limit(self):
        codes = [self.call("POST", "/redeem", {"code": "CURE-AAAA-AAAA-AAAA", "install_id": "i",
                                                "consent": {"terms": True}})[0] for _ in range(14)]
        self.assertIn(429, codes)


class ProxyAwareRateLimit(unittest.TestCase):
    def test_limit_is_per_forwarded_client_not_per_proxy(self):
        with tempfile.TemporaryDirectory() as d:
            srv, _ = s.build_server("127.0.0.1", 0, os.path.join(d, "p.db"),
                                    b"p" * 32, b"k" * 32, ADMIN, trust_proxy=True)
            threading.Thread(target=srv.serve_forever, daemon=True).start()
            base = f"http://127.0.0.1:{srv.server_address[1]}"
            body = b'{"code":"CURE-AAAA-AAAA-AAAA","install_id":"i","consent":{"terms":true,"version":1}}'

            def hit(client_ip):
                req = urllib.request.Request(base + "/redeem", method="POST", data=body, headers={
                    "Content-Type": "application/json",
                    "X-Forwarded-For": "6.6.6.6, " + client_ip})  # first entry is forged; only the last counts
                try:
                    with urllib.request.urlopen(req) as r:
                        return r.status
                except urllib.error.HTTPError as e:
                    return e.code

            same_client = [hit("10.0.0.1") for _ in range(12)]
            other_clients = [hit(f"10.0.1.{i}") for i in range(12)]
            srv.shutdown()
        self.assertIn(429, same_client)
        self.assertNotIn(429, other_clients)


def start_server(**kw):
    d = tempfile.TemporaryDirectory()
    srv, store = s.build_server("127.0.0.1", 0, os.path.join(d.name, "x.db"), b"p" * 32, b"k" * 32, ADMIN, **kw)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, d, f"http://127.0.0.1:{srv.server_address[1]}"


def post(base, path, body, headers):
    req = urllib.request.Request(base + path, method="POST", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json", **headers})
    try:
        with urllib.request.urlopen(req) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code


REDEEM = {"code": "CURE-AAAA-AAAA-AAAA", "install_id": "i", "consent": {"terms": True, "version": 1}}


class CloudflareStyleIp(unittest.TestCase):
    def test_client_ip_header_is_used_when_valid_and_ignored_when_not(self):
        srv, d, base = start_server(client_ip_header="CF-Connecting-IP")
        try:
            per_client = [post(base, "/redeem", REDEEM, {"CF-Connecting-IP": f"203.0.113.{i}"}) for i in range(12)]
            same_client = [post(base, "/redeem", REDEEM, {"CF-Connecting-IP": "198.51.100.7"}) for _ in range(12)]
            srv.limiter.hits.clear()
            garbage = [post(base, "/redeem", REDEEM, {"CF-Connecting-IP": "not-an-ip"}) for _ in range(12)]
        finally:
            srv.shutdown(); srv.server_close(); d.cleanup()
        self.assertNotIn(429, per_client)   # every visitor has their own budget
        self.assertIn(429, same_client)     # one visitor is limited
        self.assertIn(429, garbage)         # an invalid header falls back to the peer, so it cannot be used to dodge the limit

    def test_forwarding_headers_are_ignored_from_untrusted_peers(self):
        srv, d, base = start_server(client_ip_header="CF-Connecting-IP", trusted_peers=["10.9.9.9"])
        try:
            results = [post(base, "/redeem", REDEEM, {"CF-Connecting-IP": f"203.0.113.{i}"}) for i in range(12)]
        finally:
            srv.shutdown(); srv.server_close(); d.cleanup()
        self.assertIn(429, results)  # the peer (127.0.0.1) is not trusted, so forged headers change nothing


class AdminHost(unittest.TestCase):
    def test_admin_endpoint_only_answers_on_the_admin_hostname(self):
        srv, d, base = start_server(admin_host="admin.example.test")
        key = {"X-Admin-Key": ADMIN.decode()}
        try:
            on_public = post(base, "/admin/issue", {}, {**key, "Host": "invite.example.test"})
            on_admin = post(base, "/admin/issue", {}, {**key, "Host": "admin.example.test"})
            wrong_key = post(base, "/admin/issue", {}, {"X-Admin-Key": "x", "Host": "admin.example.test"})
        finally:
            srv.shutdown(); srv.server_close(); d.cleanup()
        self.assertEqual((on_public, on_admin, wrong_key), (404, 200, 401))


if __name__ == "__main__":
    unittest.main()
