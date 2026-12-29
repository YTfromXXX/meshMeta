import csv
import os
import re
import subprocess
import sys
import tempfile
import unittest

import make_email_aliases as m

HERE = os.path.dirname(os.path.abspath(__file__))


class Aliases(unittest.TestCase):
    def test_format_uniqueness_and_alphabet(self):
        aliases = m.make_aliases(300, "r", 2, 6, "cure-api.com")
        self.assertEqual(len(set(aliases)), 300)
        for a in aliases:
            self.assertRegex(a, r"^r2-[abcdefghjkmnpqrstuvwxyz23456789]{6}@cure-api\.com$")
            self.assertLessEqual(len(a.split("@")[0]), 64)  # RFC limit for the local part

    def test_rejects_bad_arguments(self):
        for kw in [dict(count=0), dict(count=501), dict(prefix="R"), dict(prefix="abcdefghi"),
                   dict(batch=0), dict(batch=100), dict(length=4), dict(domain="not a domain")]:
            args = dict(count=1, prefix="r", batch=1, length=6, domain="cure-api.com")
            args.update(kw)
            with self.assertRaises(ValueError, msg=str(kw)):
                m.make_aliases(**args)

    def test_cli_writes_a_private_file_and_never_overwrites(self):
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "a.csv")
            cmd = [sys.executable, os.path.join(HERE, "make_email_aliases.py"), "--count", "5", "--batch", "3", "--out", out]
            first = subprocess.run(cmd, capture_output=True, text=True)
            self.assertEqual(first.returncode, 0, first.stderr)
            rows = list(csv.DictReader(open(out, encoding="utf-8")))
            self.assertEqual(len(rows), 5)
            self.assertTrue(all(re.match(r"^r3-", r["alias"]) for r in rows))
            self.assertNotIn("r3-", first.stdout)  # aliases are not echoed to the terminal
            if os.name == "posix":
                self.assertEqual(oct(os.stat(out).st_mode & 0o777), "0o600")
            self.assertNotEqual(subprocess.run(cmd, capture_output=True, text=True).returncode, 0)


if __name__ == "__main__":
    unittest.main()
