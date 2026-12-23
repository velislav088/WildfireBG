# SPDX-License-Identifier: GPL-3.0-or-later
import io
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_private_data as check  # noqa: E402


class PrivateDataTest(unittest.TestCase):
    def kinds(self, text, terms=()):
        return [kind for _, _, kind, _ in check.scan("f.md", text, list(terms))]

    # Split synthetic matches so the scanner can check its own tests too.
    def test_phone_numbers(self):
        self.assertEqual(self.kinds("тел. 08" "88 123 456"), ["phone number"])
        self.assertEqual(self.kinds("тел. 08" "88 123 45"), [])  # too short
        self.assertEqual(self.kinds("тел. 08" "88123456"), ["phone number"])
        self.assertEqual(self.kinds("+35" "9 88 812 3456"), ["phone number"])
        self.assertEqual(self.kinds("+35" "9888123456"), ["phone number"])
        self.assertEqual(self.kinds("+35" "9 (88) 812-3456"), ["phone number"])
        self.assertEqual(self.kinds("version 1.08" "88123456"), [])

    def test_sentence_end_and_profile_paths(self):
        self.assertEqual(self.kinds("08" "88123456."), ["phone number"])
        self.assertEqual(self.kinds("7501" "010010."), ["ЕГН-like number"])
        for path in ("C:/Users/" "fixture/file", "D:\\Users\\" "fixture\\file", "/c/Users/" "fixture/file",
                     "/mnt/c/Users/" "fixture", "C:\\Users\\" "First Last\\file", "C:\\Users\\" "first.last",
                     "C:\\Users\\" "-fixture\\file", "C:\\Users\\" "public-fixture", "C:\\Users\\" "Public Fixture\\file",
                     "\\\\wsl.localhost\\Ubuntu\\mnt\\c\\Users\\" "fixture\\file"):
            self.assertEqual(self.kinds(path), ["Windows profile path"], path)
        for path in ("$HOME/Projects", "C:\\Users\\<name>\\file", "C:\\Users\\%USERNAME%", "/api/Users/list",
                     "C:\\Users\\Public\\Documents", "C:/Users/Default/file", "C:\\Users\\Public",
                     "Copy it to C:\\Users\\Public.", '"C:/Users/Public"',
                     "fixtures/mnt/c/Users/catalog.json"):
            self.assertEqual(self.kinds(path), [], path)

    def test_egn_checksum(self):
        self.assertTrue(check.egn_valid("7501" "010010"))
        self.assertFalse(check.egn_valid("7501" "010011"))
        self.assertFalse(check.egn_valid("1796806217"))  # a Unix time, month 96
        self.assertIn("ЕГН-like number", self.kinds("ЕГН 7501" "010010"))

    def test_email_allowlist(self):
        for ok in ("1+x@users.noreply.github.com", "gate@example.invalid", "a@host.example.invalid", "noreply@github.com"):
            self.assertEqual(self.kinds(ok), [], ok)
        self.assertEqual(self.kinds("someone@" "mail.bg"), ["e-mail address"])
        self.assertEqual(self.kinds("author@" "wildfirebg.example.com"), ["e-mail address"])

    def test_private_terms_are_redacted_in_output(self):
        found = check.scan("f.md", "Автор: Иван Иванов", ["Иван Иванов"])
        self.assertEqual(found, [("f.md", 1, "private term", "[redacted]")])

    def test_private_files_and_log_redaction(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(check, "ROOT", Path(tmp)):
            for name in ("report.PDF", "notes.docx", "slides.PptX", "contacts.local.json", "Contacts.LOCAL.JSON"):
                with self.subTest(name=name), redirect_stdout(io.StringIO()) as log:
                    (Path(tmp) / name).write_bytes(b"\x00")
                    self.assertEqual(check.main([name]), 1)
                self.assertNotIn(Path(name).stem, log.getvalue())
            for name in ("notes.rst", "scripts/ci/test_check_private_data.py"):
                file = Path(tmp) / name
                file.parent.mkdir(parents=True, exist_ok=True)
                values = ["someone@" + "mail.bg", "08" "88123456", "750101" + "0010"]
                file.write_text(" ".join(values), encoding="utf-8")
                with redirect_stdout(io.StringIO()) as log:
                    self.assertEqual(check.main([name]), 1)
                for value in values:
                    self.assertNotIn(value, log.getvalue())
                for kind in ("phone number", "e-mail address", "ЕГН-like number"):
                    self.assertIn(kind, log.getvalue())

    def test_utf16_and_binary_files(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(check, "ROOT", Path(tmp)):
            file = Path(tmp) / "export.xml"
            value = "someone@" "mail.bg"
            with redirect_stdout(io.StringIO()):
                for data in (b"\xff\xfe" + value.encode("utf-16-le"), b"\xfe\xff" + value.encode("utf-16-be")):
                    file.write_bytes(data)
                    self.assertEqual(check.main([file.name]), 1)
                file.write_bytes(b"\x00\x01 " + value.encode())  # binary files are not read as text
                self.assertEqual(check.main([file.name]), 0)

    def test_private_filename(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(check, "ROOT", Path(tmp)):
            name = "private surname.pdf"
            (Path(tmp) / name).touch()
            with patch.object(check, "private_terms", return_value=["private surname"]), redirect_stdout(io.StringIO()) as log:
                self.assertEqual(check.main([name]), 1)
            self.assertNotIn("private surname", log.getvalue())
            name = "someone@" "mail.bg.txt"
            (Path(tmp) / name).touch()
            with redirect_stdout(io.StringIO()) as log:
                self.assertEqual(check.main([name]), 1)
            self.assertNotIn("someone", log.getvalue())

    def test_short_terms_are_ignored(self):
        with patch.dict(os.environ, {"WILDFIRE_PRIVATE_TERMS": "12 кл\nИван Иванов"}):
            terms = check.private_terms()
        self.assertIn("Иван Иванов", terms)
        self.assertNotIn("12 кл", terms)


if __name__ == "__main__":
    unittest.main()
