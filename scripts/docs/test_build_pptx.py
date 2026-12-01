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
pytestmark = pytest.mark.skipif(not FRAMES.exists(), reason="run build_deck.py --frames first")


@pytest.fixture(scope="module")
def deck(tmp_path_factory):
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
    for slide, c in zip(deck.slides, copy_slides()):
        texts = [s.text_frame.text for s in slide.shapes if s.has_text_frame]
        assert any(c["title"] in t for t in texts), c["id"]


def test_no_open_markers(deck):
    for slide in deck.slides:
        for s in slide.shapes:
            if s.has_text_frame:
                assert "[TODO]" not in s.text_frame.text


def test_missing_frames_fail_the_build(tmp_path):
    with pytest.raises(FileNotFoundError):
        build_pptx.build(tmp_path / "x.pptx", tmp_path / "no-frames")
