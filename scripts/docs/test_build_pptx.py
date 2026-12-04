# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for build_pptx.py (T-091): one editable slide per deck slide, notes from copy.bg.json."""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_pptx  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
FRAMES = ROOT / "dist-docs/deck-frames"


@pytest.fixture(scope="module")
def deck(tmp_path_factory):
    if not FRAMES.exists():
        pytest.skip("run build_deck.py --frames first")
    from pptx import Presentation

    out = tmp_path_factory.mktemp("pptx") / "presentation.pptx"
    build_pptx.build(out, FRAMES)
    return Presentation(str(out))


def copy_slides():
    return json.loads((ROOT / "docs/presentation/deck/copy.bg.json").read_text(encoding="utf-8"))["slides"]


def test_one_slide_per_deck_slide(deck):
    assert len(deck.slides) == len(copy_slides())


def test_notes_are_the_deck_notes(deck):
    name = json.loads((ROOT / "docs/report/bg/project.json").read_text(encoding="utf-8"))["name"]
    for slide, c in zip(deck.slides, copy_slides()):
        assert slide.notes_slide.notes_text_frame.text == c["notes"].replace("{name}", name)


def test_titles_are_editable_text(deck):
    name = json.loads((ROOT / "docs/report/bg/project.json").read_text(encoding="utf-8"))["name"]
    for slide, c in zip(deck.slides, copy_slides()):
        texts = [s.text_frame.text for s in slide.shapes if s.has_text_frame]
        assert any(c["title"].replace("{name}", name) in t for t in texts), c["id"]


def test_no_open_markers(deck):
    for slide in deck.slides:
        for s in slide.shapes:
            if s.has_text_frame:
                assert "[TODO]" not in s.text_frame.text


def test_missing_frames_fail_the_build(tmp_path):
    with pytest.raises(FileNotFoundError):
        build_pptx.build(tmp_path / "x.pptx", tmp_path / "no-frames")


def test_every_slide_has_a_layout_and_every_key_exists():
    """A slide or key renamed in copy.bg.json must not drop text from the .pptx silently."""
    for c in copy_slides():
        assert c["id"] in build_pptx.LAYOUT, c["id"]
        for key in build_pptx.LAYOUT[c["id"]][1]:
            for k in key if isinstance(key, tuple) else (key,):
                assert k in c["text"], f"{c['id']}.{k}"


def test_footnotes_are_on_their_slides(deck):
    for slide, c in zip(deck.slides, copy_slides()):
        texts = "\n".join(s.text_frame.text for s in slide.shapes if s.has_text_frame)
        for i, note in enumerate(c.get("foot", []), 1):
            assert f"{i} {note}" in texts, f"{c['id']} footnote {i}"


def test_the_stack_slide_lists_the_tools_and_the_languages(deck):
    i, c = next((i, c) for i, c in enumerate(copy_slides()) if c["id"] == "stack")
    texts = "\n".join(s.text_frame.text for s in deck.slides[i].shapes if s.has_text_frame)
    for part in ("web", "api", "engine", "data", "qa"):
        for item in c["text"][f"{part}Tools"].split("|"):
            assert item.split("=")[0] in texts, f"{part}: {item}"
    for item in c["text"]["langs"].split("|"):
        assert item.split(":")[0] in texts, item


def test_long_slides_get_smaller_text():
    short = build_pptx.fit(["a line"] * 3, 600, 500)
    long = build_pptx.fit(["a long line of text " * 8] * 9, 600, 500)
    assert short == 16 and 10 <= long < short
    assert build_pptx.items("Vite=build|Leaflet=map", tools=True) == "Vite (build), Leaflet (map)"
    assert build_pptx.items("index (1 = a match)") == "index (1 = a match)"
    assert build_pptx.items("Python:11449:py") == "Python 11 449"
