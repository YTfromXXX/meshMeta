#!/usr/bin/env python3
"""
Make unguessable, disposable reply-to addresses for invitees, e.g. r1-k7m2qx@cure-api.com

  python3 make_email_aliases.py --count 8 --batch 1 --out aliases_batch1.csv

Design:
  * The local part holds no name, no invite code and no IP address: just a prefix, a batch number
    and random characters, so an address reveals nothing and cannot be guessed by a spammer.
  * The batch number lets you switch a whole round off at once (delete every r1-* rule).
  * Aliases are written to a CSV (mode 0600 on Linux/macOS, never overwritten) with an empty "note"
    column for YOUR private memo of who received which alias. Do not put that memo on the server
    and do not link it to invite codes: feedback is meant to stay anonymous.
"""
import argparse
import csv
import os
import re
import secrets
import sys

# No i, l, o, 0, 1: easy to read aloud and to type from a phone.
ALPHABET = "abcdefghjkmnpqrstuvwxyz23456789"
DOMAIN_RE = re.compile(r"^(?=.{1,253}$)([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$")


def make_aliases(count: int, prefix: str, batch: int, length: int, domain: str):
    if not 1 <= count <= 500:
        raise ValueError("--count must be 1-500")
    if not re.fullmatch(r"[a-z]{1,8}", prefix):
        raise ValueError("--prefix must be 1-8 lowercase letters")
    if not 1 <= batch <= 99:
        raise ValueError("--batch must be 1-99")
    if not 5 <= length <= 16:
        raise ValueError("--length must be 5-16")
    if not DOMAIN_RE.match(domain):
        raise ValueError("--domain does not look like a domain name")
    seen, out = set(), []
    while len(out) < count:
        local = f"{prefix}{batch}-" + "".join(secrets.choice(ALPHABET) for _ in range(length))
        if local not in seen:
            seen.add(local)
            out.append(f"{local}@{domain}")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--domain", default="cure-api.com")
    ap.add_argument("--count", type=int, required=True)
    ap.add_argument("--batch", type=int, default=1, help="round number; lets you retire a whole round at once")
    ap.add_argument("--prefix", default="r", help="letters before the batch number (default: r, for reviewer)")
    ap.add_argument("--length", type=int, default=6, help="random characters (31^6 is about 887 million combinations)")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    try:
        aliases = make_aliases(a.count, a.prefix, a.batch, a.length, a.domain.lower())
    except ValueError as e:
        sys.exit("error: " + str(e))
    try:
        fd = os.open(a.out, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        sys.exit(f"error: {a.out} already exists; choose another --out")
    with os.fdopen(fd, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["alias", "batch", "note (your private memo; keep it off the server)"])
        for x in aliases:
            w.writerow([x, a.batch, ""])
    where = " (readable by you only)" if os.name == "posix" else " (on Windows keep it in a folder only you can open)"
    print(f"wrote {len(aliases)} aliases to {a.out}{where}")
    print("next: add each one as a custom address in Cloudflare Email Routing (docs/email_aliases.ja.md).")


if __name__ == "__main__":
    main()
