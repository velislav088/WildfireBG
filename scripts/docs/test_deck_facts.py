# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for deck_facts.py (T-091): numbers on the slides come from the report; banned words."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from deck_facts import check, numbers_in_bg, numbers_in_en  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]


def read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def load_copy() -> dict:
    return json.loads(read("docs/presentation/deck/copy.bg.json"))


def load_allow() -> dict:
    return json.loads(read("scripts/docs/deck_facts_allow.json"))


def copy_with(slide_id: str, text: str) -> dict:
    return {"slides": [{"id": slide_id, "seconds": 30, "title": "", "text": {"a": text}, "notes": ""}]}


REPORT_EN = read("docs/report/report.md")
REPORT_BG = read("docs/report/bg/report.md")


def test_bulgarian_numbers_parse():
    assert numbers_in_bg("2 175 ха и 0,70; 9,8–13,4×") == [2175, 0.70, 9.8, 13.4]


def test_bulgarian_numbers_parse_narrow_spaces():
    assert numbers_in_bg("2 175,6 ха; 1 512 изпълнения") == [2175.6, 1512]


def test_english_numbers_parse():
    assert numbers_in_en("2,175.6 ha, 0.16 to 0.23") == [2175.6, 0.16, 0.23]


def test_number_not_in_report_fails():
    msgs = check(copy_with("open", "Изгоряха 3 000 ха"), REPORT_EN, REPORT_BG, {})
    assert any("3000" in m and "open" in m for m in msgs)


def test_number_in_notes_is_checked_too():
    copy = copy_with("open", "")
    copy["slides"][0]["notes"] = "Отнема 77,7 секунди."
    assert any("77.7" in m for m in check(copy, REPORT_EN, REPORT_BG, {}))


def test_allowlisted_number_passes():
    assert check(copy_with("open", "стъпка 33"), "", "", {"numbers": {"33": "step label"}}) == []


def test_banned_word_fails_but_fixed_sentence_passes():
    assert check(copy_with("kresna", "Моделът е валидиран"), "", "", {})
    assert check(copy_with("kresna", "Това е прогноза за пожара"), "", "", {})
    assert check(copy_with("kresna", "Слабо съвпадение, не валидиране"), "", "", {}) == []


def test_negated_banned_word_passes():
    assert check(copy_with("limits", "Сценарии, не прогнози."), "", "", {}) == []


def test_real_deck_copy_passes():
    assert check(load_copy(), REPORT_EN, REPORT_BG, load_allow()) == []


def test_a_hedged_negation_does_not_pass():
    assert check(copy_with("limits", "Това е не само прогноза."), "", "", {})
    assert check(copy_with("limits", "Не просто прогноза, а повече."), "", "", {})


def test_plain_negations_pass():
    for text in ("Сценарии, не прогнози.", "Това не е прогноза.", "Образователен модел, не оперативна прогноза."):
        assert check(copy_with("limits", text), "", "", {}) == [], text
