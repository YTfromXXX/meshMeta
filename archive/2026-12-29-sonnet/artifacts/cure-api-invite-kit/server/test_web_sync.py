"""Guards against drift between the Unity consent wording and the browser test page."""
import os
import re
import unittest

import invite_server as s

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as f:
        return f.read()


class WebMatchesUnity(unittest.TestCase):
    def test_every_japanese_consent_string_appears_in_the_page(self):
        cs = read("unity", "ConsentTexts.cs")
        consent_part = cs.split("public static class AccountTexts")[0]
        literals = re.findall(r'"([^"\n]+)"', consent_part)
        js = read("web", "app.js")
        self.assertGreater(len(literals), 15)
        missing = [x for x in literals if x not in js]
        self.assertEqual(missing, [], "consent wording differs between ConsentTexts.cs and web/app.js")

    def test_consent_version_is_the_same_everywhere(self):
        cs = read("unity", "ConsentTexts.cs")
        js = read("web", "app.js")
        unity_v = int(re.search(r"public const int Version = (\d+);", cs).group(1))
        web_v = int(re.search(r"const CONSENT_VERSION = (\d+);", js).group(1))
        self.assertEqual((unity_v, web_v), (s.CONSENT_VERSION, s.CONSENT_VERSION))

    def test_page_uses_no_inline_script_or_style(self):
        html = read("web", "index.html")
        self.assertNotRegex(html, r"<script(?![^>]*\bsrc=)")
        self.assertNotIn("style=", html)
        self.assertNotIn("onclick=", html)


if __name__ == "__main__":
    unittest.main()
