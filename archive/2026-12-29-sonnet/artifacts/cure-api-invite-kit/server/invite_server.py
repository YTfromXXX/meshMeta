#!/usr/bin/env python3
"""
Cure-API invite server (reference implementation, Python standard library only).

What it does
  POST /admin/issue   issue a one-time invite code        (needs X-Admin-Key)
  POST /redeem        exchange a code for a session token  (needs consent + current consent version)
  GET  /me            check a session token
  DELETE /me          erase the account behind the token
  GET  /health        liveness
  GET  /              browser test page (index.html, app.js, style.css from ../web)

Design rules (the "real salon" rules, as opposed to the fake one)
  * Codes are random, single-use and expire. Only an HMAC of the code is stored.
  * Redeeming needs explicit consent. Analytics consent is optional and off by default.
  * First-party only: this server sets no cookies and reads no third-party cookies.
  * Failures are deliberately uniform ("invalid_or_expired") so codes cannot be probed.
  * Per-IP rate limit on /redeem.
  * Age gate is a self-declaration. Use a real age-verification service if the
    sub-story is rated for adults only.

Run (always behind HTTPS, e.g. a reverse proxy; this process speaks plain HTTP):
  export CURE_PEPPER=$(python3 -c "import secrets;print(secrets.token_hex(32))")
  export CURE_TOKEN_KEY=$(python3 -c "import secrets;print(secrets.token_hex(32))")
  export CURE_ADMIN_KEY=$(python3 -c "import secrets;print(secrets.token_hex(24))")
  python3 invite_server.py --port 8787 --db invites.sqlite3
"""
import argparse
import base64
import hashlib
import hmac
import ipaddress
import json
import os
import re
import secrets
import sqlite3
import sys
import threading
import time
from collections import defaultdict, deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"  # no 0/O/1/I/L: easy to read aloud
CODE_RE = re.compile(r"^CURE-[A-Z2-9]{4}-[A-Z2-9]{4}-[A-Z2-9]{4}$")
MAX_BODY = 4096
RATE_WINDOW_S = 60
RATE_MAX_REDEEM = 10
TOKEN_TTL_S = 30 * 24 * 3600  # sliding: every successful /me hands out a fresh token
# The browser test page is served from fixed URLs only (no directory listing, no path lookups).
STATIC_FILES = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/index.html": ("index.html", "text/html; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
    "/style.css": ("style.css", "text/css; charset=utf-8"),
}
CSP = ("default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; "
       "img-src 'self' data:; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
CONSENT_VERSION = 1  # bump when the consent text changes; old clients must show the new screen


def require_secret(name: str) -> bytes:
    value = os.environ.get(name, "")
    if len(value) < 32:
        sys.exit(f"{name} must be set to a random string of at least 32 characters")
    return value.encode()


def b64e(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def b64d(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


class Store:
    def __init__(self, path: str, pepper: bytes):
        self.pepper = pepper
        self.lock = threading.Lock()
        self.db = sqlite3.connect(path, check_same_thread=False, isolation_level=None)
        self.db.executescript(
            """
            CREATE TABLE IF NOT EXISTS invites(
              code_hash TEXT PRIMARY KEY, scope TEXT NOT NULL, age_gate INTEGER NOT NULL,
              created_at INTEGER NOT NULL, expires_at INTEGER NOT NULL,
              used_at INTEGER, user_id TEXT);
            CREATE TABLE IF NOT EXISTS users(
              user_id TEXT PRIMARY KEY, created_at INTEGER NOT NULL,
              install_hash TEXT NOT NULL, consent_terms INTEGER NOT NULL,
              consent_analytics INTEGER NOT NULL, age_confirmed INTEGER NOT NULL,
              consent_version INTEGER NOT NULL);
            """
        )

    def h(self, value: str) -> str:
        return hmac.new(self.pepper, value.encode(), hashlib.sha256).hexdigest()

    def issue(self, scope: str, ttl_hours: int, age_gate: bool) -> str:
        code = "CURE-" + "-".join(
            "".join(secrets.choice(ALPHABET) for _ in range(4)) for _ in range(3)
        )
        now = int(time.time())
        with self.lock:
            self.db.execute(
                "INSERT INTO invites VALUES(?,?,?,?,?,NULL,NULL)",
                (self.h(code), scope, int(age_gate), now, now + ttl_hours * 3600),
            )
        return code

    def redeem(self, code, install_id, terms, analytics, age_confirmed):
        """Return (user_id, scope) or None. One atomic UPDATE decides who wins."""
        now = int(time.time())
        code_hash = self.h(code)
        user_id = "u_" + secrets.token_hex(8)
        with self.lock:
            self.db.execute("BEGIN IMMEDIATE")
            try:
                row = self.db.execute(
                    "SELECT scope, age_gate FROM invites WHERE code_hash=? "
                    "AND used_at IS NULL AND expires_at>?",
                    (code_hash, now),
                ).fetchone()
                if not row or (row[1] and not age_confirmed):
                    self.db.execute("ROLLBACK")
                    return None
                self.db.execute(
                    "UPDATE invites SET used_at=?, user_id=? WHERE code_hash=?",
                    (now, user_id, code_hash),
                )
                self.db.execute(
                    "INSERT INTO users VALUES(?,?,?,?,?,?,?)",
                    (user_id, now, self.h("install:" + install_id), 1,
                     int(analytics), int(age_confirmed), CONSENT_VERSION),
                )
                self.db.execute("COMMIT")
                return user_id, row[0]
            except Exception:
                self.db.execute("ROLLBACK")
                raise


    def user_exists(self, user_id: str) -> bool:
        with self.lock:
            return self.db.execute("SELECT 1 FROM users WHERE user_id=?", (user_id,)).fetchone() is not None

    def delete_user(self, user_id: str) -> None:
        """Erase the account. The invite stays marked as used, so a code can never be reused."""
        with self.lock:
            self.db.execute("DELETE FROM users WHERE user_id=?", (user_id,))
            self.db.execute("UPDATE invites SET user_id=NULL WHERE user_id=?", (user_id,))


class Tokens:
    def __init__(self, key: bytes):
        self.key = key

    def make(self, user_id: str, scope: str) -> str:
        body = b64e(json.dumps(
            {"uid": user_id, "scope": scope, "exp": int(time.time()) + TOKEN_TTL_S},
            separators=(",", ":")).encode())
        sig = b64e(hmac.new(self.key, body.encode(), hashlib.sha256).digest())
        return f"{body}.{sig}"

    def check(self, token: str):
        try:
            body, sig = token.split(".", 1)
            good = b64e(hmac.new(self.key, body.encode(), hashlib.sha256).digest())
            if not hmac.compare_digest(sig, good):
                return None
            data = json.loads(b64d(body))
            return data if data["exp"] > time.time() else None
        except Exception:
            return None


class RateLimiter:
    def __init__(self):
        self.hits = defaultdict(deque)
        self.lock = threading.Lock()

    def allow(self, key: str) -> bool:
        now = time.time()
        with self.lock:
            q = self.hits[key]
            while q and q[0] < now - RATE_WINDOW_S:
                q.popleft()
            if len(q) >= RATE_MAX_REDEEM:
                return False
            q.append(now)
            return True


def load_static(web_dir: str) -> dict:
    files = {}
    for url, (name, ctype) in STATIC_FILES.items():
        path = os.path.join(web_dir, name)
        if os.path.isfile(path):
            with open(path, "rb") as fh:
                files[url] = (fh.read(), ctype)
    return files


LOOPBACK = ("127.0.0.1", "::1")


def make_handler(store: Store, tokens: Tokens, admin_key: bytes, limiter: RateLimiter,
                 trust_proxy: bool = False, static: dict = None, client_ip_header: str = None,
                 admin_host: str = None, trusted_peers=LOOPBACK):
    static = static or {}
    admin_host = admin_host.lower() if admin_host else None

    class Handler(BaseHTTPRequestHandler):
        server_version = "CureInvite/1"

        def client_ip(self) -> str:
            # Behind a proxy or tunnel every connection comes from that process. Forwarding headers are believed
            # ONLY when the TCP peer is one of `trusted_peers` (loopback by default), so a client that reaches the
            # port some other way cannot forge its address.
            peer = self.client_address[0]
            if peer in trusted_peers:
                if client_ip_header:
                    # e.g. CF-Connecting-IP: set by Cloudflare itself, overwrites anything the client sent.
                    raw = self.headers.get(client_ip_header, "").strip()
                    try:
                        return str(ipaddress.ip_address(raw))
                    except ValueError:
                        pass  # missing or not an IP: fall back to the peer address
                elif trust_proxy:
                    # The LAST X-Forwarded-For entry is the one OUR proxy appended; earlier ones can be forged.
                    forwarded = self.headers.get("X-Forwarded-For", "")
                    if forwarded:
                        return forwarded.split(",")[-1].strip()[:64]
            return peer

        def log_message(self, fmt, *args):  # never log request bodies or codes
            sys.stderr.write("%s %s\n" % (self.client_ip(), fmt % args))

        def send_json(self, status, obj):
            raw = json.dumps(obj).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(raw)

        def send_static(self, body: bytes, ctype: str):
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Content-Security-Policy", CSP)
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.end_headers()
            self.wfile.write(body)

        def read_json(self):
            try:
                n = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                return None
            if n <= 0 or n > MAX_BODY:
                return None
            try:
                data = json.loads(self.rfile.read(n))
                return data if isinstance(data, dict) else None
            except ValueError:
                return None

        def do_GET(self):
            route = self.path.split("?", 1)[0]
            if route in static:
                return self.send_static(*static[route])
            if self.path == "/health":
                return self.send_json(200, {"ok": True})
            if self.path == "/me":
                auth = self.headers.get("Authorization", "")
                data = tokens.check(auth[7:]) if auth.startswith("Bearer ") else None
                # A valid signature is not enough: a deleted account must not stay logged in
                # (otherwise the sliding renewal below would keep handing it fresh tokens).
                if not data or not store.user_exists(data["uid"]):
                    return self.send_json(401, {"error": "unauthorized"})
                # Sliding session: a player who opens the app at least once per TTL never gets locked out
                # (an invite code is single-use, so an expired token cannot be replaced by logging in again).
                return self.send_json(200, {"user_id": data["uid"], "scope": data["scope"],
                                            "token": tokens.make(data["uid"], data["scope"])})
            self.send_json(404, {"error": "not_found"})

        def do_DELETE(self):
            auth = self.headers.get("Authorization", "")
            data = tokens.check(auth[7:]) if auth.startswith("Bearer ") else None
            if self.path != "/me" or not data:
                return self.send_json(401 if self.path == "/me" else 404, {"error": "unauthorized"})
            store.delete_user(data["uid"])
            self.send_json(200, {"deleted": True})

        def do_POST(self):
            body = self.read_json()
            if body is None:
                return self.send_json(400, {"error": "bad_request"})
            if self.path == "/admin/issue":
                # With --admin-host, the public hostname never exposes this endpoint at all.
                if admin_host and self.headers.get("Host", "").split(":")[0].lower() != admin_host:
                    return self.send_json(404, {"error": "not_found"})
                given = self.headers.get("X-Admin-Key", "").encode()
                if not hmac.compare_digest(given, admin_key):
                    return self.send_json(401, {"error": "unauthorized"})
                ttl = body.get("ttl_hours", 72)
                scope = str(body.get("scope", "substory"))[:32]
                if not isinstance(ttl, int) or not 1 <= ttl <= 24 * 30:
                    return self.send_json(400, {"error": "bad_request"})
                code = store.issue(scope, ttl, bool(body.get("age_gate", False)))
                return self.send_json(200, {"code": code, "expires_in_hours": ttl})
            if self.path == "/redeem":
                if not limiter.allow(self.client_ip()):
                    return self.send_json(429, {"error": "too_many_requests"})
                code = str(body.get("code", "")).strip().upper()
                install_id = str(body.get("install_id", ""))[:64]
                consent = body.get("consent") if isinstance(body.get("consent"), dict) else {}
                if not CODE_RE.match(code) or not install_id:
                    return self.send_json(400, {"error": "invalid_or_expired"})
                if consent.get("terms") is not True:
                    return self.send_json(400, {"error": "consent_required"})
                if consent.get("version") != CONSENT_VERSION:
                    return self.send_json(400, {"error": "consent_outdated"})
                res = store.redeem(code, install_id, True,
                                   consent.get("analytics") is True,
                                   body.get("age_confirmed") is True)
                if not res:
                    return self.send_json(400, {"error": "invalid_or_expired"})
                user_id, scope = res
                return self.send_json(200, {"token": tokens.make(user_id, scope),
                                            "user_id": user_id, "scope": scope})
            self.send_json(404, {"error": "not_found"})

    return Handler


def build_server(host, port, db_path, pepper, token_key, admin_key, trust_proxy=False, web_dir=None,
                 client_ip_header=None, admin_host=None, trusted_peers=LOOPBACK):
    store = Store(db_path, pepper)
    limiter = RateLimiter()
    web_dir = web_dir or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "web")
    handler = make_handler(store, Tokens(token_key), admin_key, limiter, trust_proxy, load_static(web_dir),
                           client_ip_header, admin_host, tuple(trusted_peers))
    srv = ThreadingHTTPServer((host, port), handler)
    srv.limiter = limiter  # exposed so tests can reset it
    return srv, store


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8787)
    ap.add_argument("--db", default="invites.sqlite3")
    ap.add_argument("--web-dir", default=None, help="folder with index.html, app.js, style.css (default: ../web)")
    ap.add_argument("--trust-proxy", action="store_true",
                    help="use the last X-Forwarded-For entry as client IP (only behind YOUR reverse proxy)")
    ap.add_argument("--client-ip-header", default=None, metavar="NAME",
                    help="take the client IP from this header, e.g. CF-Connecting-IP (Cloudflare Tunnel)")
    ap.add_argument("--admin-host", default=None, metavar="HOST",
                    help="serve /admin/* only for this Host header, e.g. admin.cure-api.com")
    ap.add_argument("--trusted-peers", default="127.0.0.1,::1",
                    help="comma-separated peer addresses whose forwarding headers are believed (default: loopback)")
    a = ap.parse_args()
    if a.trust_proxy and a.client_ip_header:
        ap.error("use either --trust-proxy or --client-ip-header, not both")
    srv, _ = build_server(a.host, a.port, a.db, require_secret("CURE_PEPPER"),
                          require_secret("CURE_TOKEN_KEY"), require_secret("CURE_ADMIN_KEY"), a.trust_proxy, a.web_dir,
                          a.client_ip_header, a.admin_host, [x.strip() for x in a.trusted_peers.split(",") if x.strip()])
    print(f"listening on http://{a.host}:{a.port} (put HTTPS in front of this)")
    srv.serve_forever()
