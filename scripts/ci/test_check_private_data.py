# SPDX-License-Identifier: GPL-3.0-or-later
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_private_data as check  # noqa: E402


class PrivateDataTest(unittest.TestCase):
    def kinds(self, text, terms=()):
        return [kind for _, _, kind, _ in check.scan("f.md", text, list(terms))]

    def test_phone_numbers(self):
        self.assertEqual(self.kinds("тел. 0888 123 456"), ["phone number"])
        self.assertEqual(self.kinds("тел. 0888 123 45"), [])  # too short
        self.assertEqual(self.kinds("тел. 0888123456"), ["phone number"])
        self.assertEqual(self.kinds("+359 88 812 3456"), ["phone number"])
        self.assertEqual(self.kinds("+359888123456"), ["phone number"])
        self.assertEqual(self.kinds("+359 (88) 812-3456"), ["phone number"])
        self.assertEqual(self.kinds("version 1.0888123456"), [])

    def test_egn_checksum(self):
        self.assertTrue(check.egn_valid("7501010010"))
        self.assertFalse(check.egn_valid("7501010011"))
        self.assertFalse(check.egn_valid("1796806217"))  # a Unix time, month 96
        self.assertIn("ЕГН-like number", self.kinds("ЕГН 7501010010"))

    def test_email_allowlist(self):
        for ok in ("1+x@users.noreply.github.com", "gate@example.invalid", "a@host.example.invalid", "noreply@github.com"):
            self.assertEqual(self.kinds(ok), [], ok)
        self.assertEqual(self.kinds("someone@mail.bg"), ["e-mail address"])
        self.assertEqual(self.kinds("author@wildfirebg.example.com"), ["e-mail address"])

    def test_private_terms_are_redacted_in_output(self):
        found = check.scan("f.md", "Автор: Иван Иванов", ["Иван Иванов"])
        self.assertEqual(found, [("f.md", 1, "private term", "[redacted]")])

    def test_short_terms_are_ignored(self):
        import os
        os.environ["WILDFIRE_PRIVATE_TERMS"] = "12 кл\nИван Иванов"
        try:
            terms = check.private_terms()
        finally:
            del os.environ["WILDFIRE_PRIVATE_TERMS"]
        self.assertIn("Иван Иванов", terms)
        self.assertNotIn("12 кл", terms)


if __name__ == "__main__":
    unittest.main()
