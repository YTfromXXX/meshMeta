#!/usr/bin/env python3
"""
Issue several single-use invite codes at once, e.g. one per reviewer.

  export CURE_ADMIN_KEY=...            # the same admin key the server was started with
  # behind Cloudflare Access also: CF_ACCESS_CLIENT_ID and CF_ACCESS_CLIENT_SECRET (a service token)
  python3 issue_test_codes.py --base-url https://invite.example.com \\
      --count 8 --until 2027-01-14T23:59:00+09:00

The codes are written to a CSV file (mode 0600 on Linux/macOS, never overwritten) and NOT printed to the terminal,
so they do not end up in shell history or screen recordings. The CSV holds labels like "reviewer-01",
not people's names: keep the label -> person mapping somewhere private of your own, or do not keep
it at all (feedback is meant to be anonymous).
"""
import argparse
import csv
import datetime as dt
import json
import math
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

MAX_TTL_HOURS = 24 * 30  # the server's upper limit


def die(message: str):
    sys.exit("error: " + message)


def ttl_hours_until(until: str) -> int:
    try:
        when = dt.datetime.fromisoformat(until)
    except ValueError:
        die(f"--until must look like 2027-01-14T23:59:00+09:00 (got {until!r})")
    if when.tzinfo is None:
        die("--until needs a time zone offset, e.g. +09:00 or Z, so nobody has to guess")
    seconds = (when - dt.datetime.now(dt.timezone.utc)).total_seconds()
    hours = math.ceil(seconds / 3600)
    if hours < 1:
        die("--until is in the past")
    if hours > MAX_TTL_HOURS:
        die(f"--until is {hours} hours away; the server allows at most {MAX_TTL_HOURS} (30 days)")
    return hours


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base-url", default="http://127.0.0.1:8787")
    ap.add_argument("--count", type=int, help="number of codes (labels reviewer-01, reviewer-02, ...)")
    ap.add_argument("--labels", help="comma-separated labels instead of --count")
    ap.add_argument("--until", required=True, help="expiry as ISO time with offset, e.g. 2027-01-14T23:59:00+09:00")
    ap.add_argument("--scope", default="substory")
    ap.add_argument("--age-gate", action="store_true", help="require the age declaration for these codes")
    ap.add_argument("--out", default="issued_codes.csv")
    a = ap.parse_args()

    if bool(a.count) == bool(a.labels):
        die("give exactly one of --count or --labels")
    labels = [x.strip() for x in a.labels.split(",") if x.strip()] if a.labels else \
             [f"reviewer-{i:02d}" for i in range(1, a.count + 1)]
    if not labels or len(labels) != len(set(labels)) or len(labels) > 200:
        die("labels must be 1-200 unique names")

    key = os.environ.get("CURE_ADMIN_KEY", "")
    if len(key) < 32:
        die("set CURE_ADMIN_KEY (the server's admin key) in the environment")

    # Optional Cloudflare Access service token: lets this script pass the Access gate in front of the admin hostname.
    access_id = os.environ.get("CF_ACCESS_CLIENT_ID", "")
    access_secret = os.environ.get("CF_ACCESS_CLIENT_SECRET", "")
    if bool(access_id) != bool(access_secret):
        die("set both CF_ACCESS_CLIENT_ID and CF_ACCESS_CLIENT_SECRET (an Access service token), or neither")
    access_headers = {"CF-Access-Client-Id": access_id, "CF-Access-Client-Secret": access_secret} if access_id else {}

    host = urllib.parse.urlparse(a.base_url).hostname or ""
    if not a.base_url.startswith("https://") and host not in ("127.0.0.1", "localhost"):
        die("the admin key must not travel over plain http; use an https:// URL (http is allowed for localhost only)")

    ttl = ttl_hours_until(a.until)

    # O_EXCL: refuse to overwrite an earlier file full of live codes.
    try:
        fd = os.open(a.out, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        die(f"{a.out} already exists; choose another --out (or move the old file away)")

    issued = 0
    failure = None
    with os.fdopen(fd, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["label", "code", "expires_in_hours_at_issue", "scope", "age_gate"])
        for label in labels:
            req = urllib.request.Request(
                a.base_url.rstrip("/") + "/admin/issue", method="POST",
                data=json.dumps({"ttl_hours": ttl, "scope": a.scope, "age_gate": a.age_gate}).encode(),
                headers={"Content-Type": "application/json", "X-Admin-Key": key, **access_headers})
            try:
                with urllib.request.urlopen(req, timeout=15) as r:
                    code = json.loads(r.read())["code"]
            except urllib.error.HTTPError as e:
                failure = f"server answered {e.code}"
                break
            except (urllib.error.URLError, TimeoutError) as e:
                failure = f"could not reach the server ({e})"
                break
            w.writerow([label, code, ttl, a.scope, int(a.age_gate)])
            f.flush()
            issued += 1

    if failure:
        if issued == 0:
            os.unlink(a.out)  # do not leave an empty file that blocks the next attempt
            die(f"{failure}; nothing was issued")
        die(f"{failure} after {issued} code(s); {a.out} holds those {issued}")

    private = " (readable by you only)" if os.name == "posix" else " (on Windows keep it in a folder only you can open)"
    print(f"issued {issued} code(s), valid for about {ttl} hours (until {a.until}); saved to {a.out}{private}")
    print("codes are single-use: send each person their OWN code, in its own message.")


if __name__ == "__main__":
    main()
