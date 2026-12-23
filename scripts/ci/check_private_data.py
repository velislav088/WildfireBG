# SPDX-License-Identifier: GPL-3.0-or-later
"""Fail when personal data appears in a tracked file (WIL-149).

The repository is public. Names, school, town, phone numbers, e-mail addresses and the ЕГН of the
author and the mentor live only in the untracked docs/report/bg/contacts.local.json and reach the
documents at build time (scripts/docs/private_fields.py).

Generated documents and local contacts are private. Check filenames and all text
files regardless of extension. Only report locations and categories in CI.

Two kinds of text rule:
- generic patterns, safe to publish: Bulgarian phone numbers, a 10-digit number with a valid ЕГН
  checksum, and e-mail addresses outside the allowlist below;
- private terms, never written in this repository: every value of the local contacts file (when it
  exists) plus the lines of the WILDFIRE_PRIVATE_TERMS environment variable (a CI secret).

    python scripts/ci/check_private_data.py            # tracked files
    python scripts/ci/check_private_data.py FILE ...   # these files only
"""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONTACTS = Path(os.environ.get("WILDFIRE_DOC_CONTACTS") or ROOT / "docs/report/bg/contacts.local.json")
DOCUMENT_SUFFIXES = {".pdf", ".docx", ".pptx"}

# Windows, Git Bash and WSL forms. A placeholder such as <name> or %USERNAME% does not match.
# Public and Default are shared folders, not people.
PROFILE = re.compile(r"(?i)(?:\b[A-Z]:|\\mnt[/\\]+[A-Z]|(?<![\w.])(?:/mnt)?/[A-Z])[/\\]+Users[/\\]+"
                     r"(?!(?:Public|Default)(?![\w-]|[. ]+\w))[\w-]")
PHONE = re.compile(r"(?<![\d.+])(?:\+359|00359|0)[\s-]?\(?8[789]\)?(?:[\s-]?\d){7}(?!\d|\.\d)")
TEN_DIGITS = re.compile(r"(?<![\d.])\d{10}(?!\d|\.\d)")
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")
EMAIL_OK = re.compile(r"(?i)@users\.noreply\.github\.com$|^(?:no-?reply|noreply)@|@example\.(?:com|org|net|bg|test|invalid)$"
                      r"|\.(?:invalid|test|example|localhost)$|@localhost$")


def egn_valid(digits: str) -> bool:
    month, day = int(digits[2:4]), int(digits[4:6])
    if not (1 <= month <= 12 or 21 <= month <= 32 or 41 <= month <= 52) or not 1 <= day <= 31:
        return False
    weights = (2, 4, 8, 5, 10, 9, 7, 3, 6)
    check = sum(w * int(d) for w, d in zip(weights, digits)) % 11
    return (0 if check == 10 else check) == int(digits[9])


def private_terms() -> list:
    terms = [t.strip() for t in os.environ.get("WILDFIRE_PRIVATE_TERMS", "").splitlines()]
    if CONTACTS.exists():
        for value in json.loads(CONTACTS.read_text(encoding="utf-8")).values():
            if isinstance(value, str) and not value.startswith("["):
                terms.append(value.strip())
    # Short terms can match ordinary text.
    return sorted({t for t in terms if len(t) >= 6}, key=len, reverse=True)


def tracked_files() -> list:
    out = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True).stdout
    return [p for p in out.decode("utf-8").split("\0") if p]


def scan(path: str, text: str, terms: list) -> list:
    findings = []
    for number, line in enumerate(text.splitlines(), 1):
        if PROFILE.search(line):
            findings.append((path, number, "Windows profile path", "[redacted]"))
        for match in PHONE.finditer(line):
            findings.append((path, number, "phone number", match.group(0)))
        for match in TEN_DIGITS.finditer(line):
            if egn_valid(match.group(0)):
                findings.append((path, number, "ЕГН-like number", match.group(0)))
        for match in EMAIL.finditer(line):
            if not EMAIL_OK.search(match.group(0)):
                findings.append((path, number, "e-mail address", match.group(0)))
        lowered = line.casefold()
        for term in terms:
            if term.casefold() in lowered:
                findings.append((path, number, "private term", "[redacted]"))
    return findings


def main(argv: list) -> int:
    terms = private_terms()
    paths = argv or tracked_files()
    findings = []
    for rel in paths:
        file = ROOT / rel
        if scan(rel, rel, terms):
            findings.append(("[redacted path]", 0, "private filename", ""))
            continue
        if file.suffix.lower() in DOCUMENT_SUFFIXES or file.name.lower() == "contacts.local.json":
            # The name of a document can be a person's name that no private term covers.
            folder = Path(rel).parent.as_posix()
            findings.append((f"{folder}/[redacted]{file.suffix.lower()}", 0, "private document or contacts file", ""))
            continue
        if not file.is_file() or file.is_symlink():
            continue
        data = file.read_bytes()
        if data.startswith((b"\xff\xfe", b"\xfe\xff")):
            text = data.decode("utf-16", errors="replace")
        elif b"\0" in data:
            continue
        else:
            text = data.decode("utf-8", errors="replace")
        findings += scan(rel, text, terms)
    allow = ROOT / "scripts/ci/private_data_allowlist.txt"
    allowed = {line.strip() for line in allow.read_text(encoding="utf-8").splitlines()
               if line.strip() and not line.startswith("#")} if allow.exists() else set()
    findings = [f for f in findings if f[3] in ("", "[redacted]") or f"{f[0]}:{f[3]}" not in allowed]
    for path, number, kind, _ in findings:
        location = f"{path}:{number}" if number else path
        print(f"{location}: {kind}")
    source = "contacts file and secret" if CONTACTS.exists() else ("secret" if os.environ.get("WILDFIRE_PRIVATE_TERMS") else "none")
    print(f"checked {len(paths)} file(s); private terms from: {source}; findings: {len(findings)}")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
