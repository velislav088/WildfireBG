# SPDX-License-Identifier: GPL-3.0-or-later
"""Build the editable .pptx of the motion deck (T-091), 16:9, Bulgarian.

Each slide's background is the deck's own final frame with its text hidden
(dist-docs/deck-frames/, from build_deck.py --frames); the text goes back on top as real,
editable PowerPoint text from docs/presentation/deck/copy.bg.json, with the speaker notes. Arial
has full Cyrillic in PowerPoint and Google Slides, so there is no font to embed.

    python scripts/docs/build_deck.py --frames
    python scripts/docs/build_pptx.py [--out dist-docs/presentation.pptx]
"""

import argparse
import json
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.util import Emu, Inches, Pt

from private_fields import fill_tree, read_contacts

ROOT = Path(__file__).resolve().parents[2]
FONT = "Arial"
W, H = Inches(13.333), Inches(7.5)
PX = W / 1920  # one stage pixel
# The light tokens of web/src/tokens.css: sage 2 surface, sage 12 ink, sage 11 secondary ink.
SURFACE, INK, INK2 = RGBColor(0xF7, 0xF9, 0xF8), RGBColor(0x1A, 0x21, 0x1E), RGBColor(0x5F, 0x65, 0x63)
RULE = RGBColor(0xD7, 0xDA, 0xD9)

# Where each slide's text sits on the stage (as in deck.css), and which copy keys it shows.
LEFT, RIGHT, FULL = (72, 72, 760), (1088, 72, 760), (72, 72, 1776)
LAYOUT = {
    "title": (LEFT, ["tagline", ("author", "klass"), ("school", "town"), ("supLabel", "supervisor"), "event", "year",
                     "category"]),
    "open": (RIGHT, ["lead", "byline", "place", "wind"]),
    "problem": (LEFT, ["lead", "body", "hero", "caption", ("f0", "f0d"), ("f1", "f1d"), ("f2", "f2d"), "honest"]),
    "ensemble": (RIGHT, ["one", "two", "many", "count", "note"]),
    "model": (LEFT, ["lead", "formula", "calm", "windy", "uphill", "computed"]),
    "demo": (LEFT, ["lead", ("s1", "s1d"), ("s2", "s2d"), ("s3", "s3d"), "w1", "w2", "w3", "cue", "fallback"]),
    "system": (LEFT, ["lead", ("s1", "s1d"), ("s2", "s2d"), ("s3", "s3d"), ("s4", "s4d")]),
    "stack": (FULL, ["lead", ("web", "webLang", "webTools"), ("api", "apiLang", "apiTools"),
                     ("engine", "engineLang", "engineTools"), ("data", "dataLang", "dataTools"),
                     ("qa", "qaWhere", "qaTools"), "langs", "src"]),
    "gpu": (RIGHT, ["lead", "case", ("b1hero", "b1"), ("b2hero", "b2"), ("b3hero", "b3"), "fit", "honest"]),
    "kresna": (RIGHT, ["lead", "scar", ("gap", "gapNote"), "jaccard", ("j0", "v0"), ("j1", "v1"), ("j2", "v2"), "area",
                       "verdict"]),
    "engineering": (FULL, [("n1", "l1"), ("n2", "l2"), ("n3", "l3"), ("n4", "l4"), "tests", "hSec", "sec1", "sec2",
                           "sec3", "hStd", ("std1", "std2", "std3", "std4", "std5")]),
    "limits": (FULL, ["lead", "hLimits", "i1", "i2", "i3", "i4", "i5", "hNext", "x1", "x2", "x3", "x4"]),
    "close": (RIGHT, [("n1", "l1"), ("n2", "l2"), ("n3", "l3"), ("n4", "l4"), "url", "licence"]),
    "b1": (FULL, ["i1", "i2", "i3", "i4", "i5", "i6"]),
    "b2": (FULL, ["hReal", "r1", "r2", "r3", "r4", "r5", "hSimple", "s1", "s2", "s3", "s4", "s5"]),
    "b3": (FULL, ["i1", "i2", "i3", "i4"]),
}


def project_name() -> str:
    return json.loads((ROOT / "docs/report/bg/project.json").read_text(encoding="utf-8"))["name"]


def load_copy() -> list:
    name = project_name()
    text = (ROOT / "docs/presentation/deck/copy.bg.json").read_text(encoding="utf-8").replace("{name}", name)
    return fill_tree(json.loads(text), read_contacts())["slides"]


def items(value: str, tools: bool = False) -> str:
    # Lists in the copy are "|"-separated: one line, comma-separated. A "name=what" item (the stack
    # slide's tools) reads "name (what)"; a "name:lines:icon" item (its languages) "name lines".
    out = []
    for item in value.split("|"):
        if tools and "=" in item:
            name, what = item.split("=", 1)
            item = f"{name} ({what})"
        elif item.count(":") == 2 and item.split(":")[1].isdigit():
            name, count, _ = item.split(":")
            item = name + " " + f"{int(count):,}".replace(",", " ")
        out.append(item)
    return ", ".join(out)


def line(text: dict, key) -> str:
    if isinstance(key, tuple):
        if len(key) == 3 and key[2].endswith("Tools"):
            # A part of the stack: "Name, languages: tools".
            return f"{text[key[0]]}, {items(text[key[1]])}: {items(text[key[2]], tools=True)}"
        sep = ", " if len(key) > 2 else ": "
        return sep.join(items(text[k]) for k in key)
    return items(text[key])


def fit(lines: list, width_pt: float, height_pt: float) -> int:
    """The largest body size, 16 pt down to 10, at which the title and the lines fit the box.

    PowerPoint does not shrink text on open, so the wrap is estimated: Arial averages about half
    an em a character, a line is 1.2 em, and every paragraph adds 6 pt before it."""
    for size in range(16, 9, -1):
        per_line = max(1, int(width_pt / (size * 0.52)))
        rows = sum(-(-max(1, len(text)) // per_line) for text in lines)
        if 30 * 1.2 * 2 + rows * size * 1.2 + len(lines) * 6 <= height_pt:
            return size
    return 10


def add_slide(deck, c: dict, frame: Path | None) -> None:
    slide = deck.slides.add_slide(deck.slide_layouts[6])  # blank
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = SURFACE
    if frame and frame.exists():
        slide.shapes.add_picture(str(frame), 0, 0, width=W, height=H)
    (x, y, w), keys = LAYOUT.get(c["id"], (FULL, []))
    lines = [line(c["text"], k) for k in keys if (all(i in c["text"] for i in k) if isinstance(k, tuple) else k in c["text"])]
    # Leave the foot of the slide to the footnotes.
    height = H - 2 * Emu(int(72 * PX)) - (Emu(int(40 * PX)) if c.get("foot") else 0)
    if (x, y, w) != FULL:
        panel = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Emu(int(x * PX)), Emu(int(y * PX)),
                                       Emu(int(w * PX)), height)
        panel.adjustments[0] = 0.05
        panel.fill.solid()
        panel.fill.fore_color.rgb = SURFACE
        panel.line.color.rgb = RULE
        panel.shadow.inherit = False
    pad = Emu(int(40 * PX))
    box = slide.shapes.add_textbox(Emu(int(x * PX)) + pad, Emu(int(y * PX)) + pad, Emu(int(w * PX)) - 2 * pad,
                                   height - 2 * pad)
    frame_ = box.text_frame
    frame_.word_wrap = True
    first = frame_.paragraphs[0]
    run = first.add_run()
    run.text = c["title"]
    run.font.name, run.font.size, run.font.bold, run.font.color.rgb = FONT, Pt(30), True, INK
    size = fit(lines, (Emu(int(w * PX)) - 2 * pad) / 12700, (height - 2 * pad) / 12700)
    for text in lines:
        p = frame_.add_paragraph()
        p.space_before = Pt(6)
        r = p.add_run()
        r.text = text
        r.font.name, r.font.size, r.font.color.rgb = FONT, Pt(size), INK2
    foot = c.get("foot") or []
    if foot:
        # The footnotes, numbered as on the stage, in a box under the text (deck.css: .footnotes).
        note = slide.shapes.add_textbox(Emu(int(60 * PX)), H - Emu(int(76 * PX)), W - Emu(int(240 * PX)),
                                        Emu(int(60 * PX)))
        note.text_frame.word_wrap = True
        # A surface fill keeps the notes legible where the frame has a map under them.
        note.fill.solid()
        note.fill.fore_color.rgb = SURFACE
        for i, text in enumerate(foot, 1):
            p = note.text_frame.paragraphs[0] if i == 1 else note.text_frame.add_paragraph()
            r = p.add_run()
            r.text = f"{i} {text}"
            r.font.name, r.font.size, r.font.color.rgb = FONT, Pt(9), INK2
    slide.notes_slide.notes_text_frame.text = c["notes"]


def build(out: Path, frames: Path) -> Path:
    slides = load_copy()
    missing = [f"{i:02d}-{c['id']}.png" for i, c in enumerate(slides) if not (frames / f"{i:02d}-{c['id']}.png").exists()]
    if missing:
        raise FileNotFoundError(f"missing frames in {frames}: {', '.join(missing)}; run build_deck.py --frames first")
    deck = Presentation()
    deck.slide_width, deck.slide_height = W, H
    for i, c in enumerate(slides):
        add_slide(deck, c, frames / f"{i:02d}-{c['id']}.png")
    out.parent.mkdir(parents=True, exist_ok=True)
    deck.save(out)
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--out", type=Path, default=ROOT / "dist-docs/presentation.pptx")
    parser.add_argument("--frames", type=Path, default=ROOT / "dist-docs/deck-frames")
    args = parser.parse_args()
    print(f"wrote {build(args.out, args.frames)}")
