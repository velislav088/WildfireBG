# SPDX-License-Identifier: GPL-3.0-or-later
"""Facts and wording check of the motion deck's copy (T-091).

Every number written on a slide or in the speaker notes (docs/presentation/deck/copy.bg.json) must be
a number of the English or the Bulgarian report, or be allowlisted with a reason
(scripts/docs/deck_facts_allow.json). Simulation output is never called a forecast, a prediction or
an alert, and the model is never called validated; a negated use ("не прогноза") is allowed.

    python scripts/docs/deck_facts.py      # exit 1 and one line per problem
"""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SPACES = "   "
BG_NUMBER = re.compile(rf"\d{{1,3}}(?:[{SPACES}]\d{{3}})+(?:,\d+)?|\d+(?:,\d+)?")
EN_NUMBER = re.compile(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?")
BANNED = re.compile(r"прогноз\w*|предсказ\w*|тревог\w*|валидир\w*", re.IGNORECASE)
FIXED = ["Слабо съвпадение, не валидиране"]
DEFAULT_ALLOWED = {float(n) for n in range(11)} | {2017.0, 2026.0}


def numbers_in_bg(text: str) -> list:
    out = []
    for m in BG_NUMBER.findall(text):
        value = float(re.sub(f"[{SPACES}]", "", m).replace(",", "."))
        out.append(int(value) if value.is_integer() and "," not in m else value)
    return out


def numbers_in_en(text: str) -> list:
    out = []
    for m in EN_NUMBER.findall(text):
        value = float(m.replace(",", ""))
        out.append(int(value) if value.is_integer() and "." not in m else value)
    return out


def _key(value: float) -> float:
    return round(float(value), 6)


def _fields(slide: dict) -> list:
    return [("title", slide.get("title", "")), ("kicker", slide.get("kicker", "")), ("notes", slide.get("notes", ""))] + [
        (f"text.{k}", v) for k, v in slide.get("text", {}).items()] + [
        (f"foot.{i}", v) for i, v in enumerate(slide.get("foot", []))]


HEDGES = {"само", "просто", "точно", "съвсем", "непременно"}


def _negated(text: str, start: int) -> bool:
    """True for "не прогноза", "не е прогноза", "не оперативна прогноза"; false for "не само прогноза"."""
    m = re.search(r"(?:^|\W)не((?:\s+\w+){0,2})\s*$", text[max(0, start - 30):start], re.IGNORECASE)
    return m is not None and not (set(m.group(1).lower().split()) & HEDGES)


def check(copy: dict, report_en: str, report_bg: str, allow: dict) -> list:
    known = {_key(v) for v in numbers_in_en(report_en)} | {_key(v) for v in numbers_in_bg(report_bg)}
    known |= {_key(v) for v in DEFAULT_ALLOWED}
    known |= {_key(float(k.replace(",", "."))) for k in allow.get("numbers", {})}
    messages = []
    for slide in copy.get("slides", []):
        for field, text in _fields(slide):
            for value in numbers_in_bg(text):
                if _key(value) not in known:
                    messages.append(f"{slide['id']}.{field}: {value:g} not in the report")
            plain = text
            for sentence in FIXED:
                plain = plain.replace(sentence, "")
            for m in BANNED.finditer(plain):
                if not _negated(plain, m.start()):
                    messages.append(f"{slide['id']}.{field}: banned word '{m.group(0)}'")
    return messages


def main() -> int:
    copy = json.loads((ROOT / "docs/presentation/deck/copy.bg.json").read_text(encoding="utf-8"))
    allow = json.loads((ROOT / "scripts/docs/deck_facts_allow.json").read_text(encoding="utf-8"))
    messages = check(copy, (ROOT / "docs/report/report.md").read_text(encoding="utf-8"),
                     (ROOT / "docs/report/bg/report.md").read_text(encoding="utf-8"), allow)
    for line in messages:
        print(line)
    return 1 if messages else 0


if __name__ == "__main__":
    sys.exit(main())
