# SPDX-License-Identifier: GPL-3.0-or-later
"""Builds the editable .docx copy of the Bulgarian documentation (T-081, Appendix 1).

    python scripts/docs/build_docx.py            -> dist-docs/<project name>.docx

Same source as the PDF (docs/report/bg/report.md), the same contacts (docs/report/bg/contacts.local.json
or the file named by WILDFIRE_DOC_CONTACTS) and the same project name (docs/report/bg/project.json).
A4, Times New Roman 12 pt, line spacing 1.5 everywhere, tables included. Needs python-docx and PyMuPDF
(scripts/docs/requirements.txt); PyMuPDF renders SVG figures to PNG, because Word cannot embed SVG from
python-docx. Handles the Markdown subset the report
uses: headings, paragraphs, **bold**, *italic*, `code`, fenced code, bullet lists, tables and images.
"""

import json
import os
import re
import sys
import tempfile
from pathlib import Path

import pymupdf

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Mm, Pt

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "docs/report/bg/report.md"
FONT = "Times New Roman"


def project_name() -> str:
    return json.loads((ROOT / "docs/report/bg/project.json").read_text(encoding="utf-8"))["name"]


def read_contacts() -> dict:
    path = Path(os.environ.get("WILDFIRE_DOC_CONTACTS") or ROOT / "docs/report/bg/contacts.local.json")
    if not path.exists():
        print(f"no contacts file at {path}: phone numbers and e-mail addresses stay as [TODO] markers")
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def fill(markdown: str, contacts: dict, name: str) -> str:
    return re.sub(r"\{\{(\w+)\}\}", lambda m: name if m[1] == "project_name" else contacts.get(m[1], f"[TODO: {m[1]}]"), markdown)


def style_run(run, bold=None, italic=None, mono=False) -> None:
    run.font.name = FONT
    run._element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
    run.font.size = Pt(12)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic


def add_inline(paragraph, text: str, bold=False, italic=False) -> None:
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"\1", text)
    for part in re.split(r"(\*\*[^*]+\*\*|\*[^*\n]+\*|`[^`]+`)", text):
        if not part:
            continue
        if part.startswith("**"):
            style_run(paragraph.add_run(part[2:-2]), bold=True, italic=italic)
        elif part.startswith("*") and len(part) > 2:
            style_run(paragraph.add_run(part[1:-1]), bold=bold, italic=True)
        elif part.startswith("`"):
            style_run(paragraph.add_run(part[1:-1]), bold=bold, italic=italic)
        else:
            style_run(paragraph.add_run(part), bold=bold, italic=italic)


def spaced(paragraph, after=2) -> None:
    paragraph.paragraph_format.line_spacing = 1.5
    paragraph.paragraph_format.space_after = Pt(after)
    paragraph.paragraph_format.space_before = Pt(0)


def build() -> Path:
    name = project_name()
    markdown = fill(SOURCE.read_text(encoding="utf-8"), read_contacts(), name)
    doc = Document()
    section = doc.sections[0]
    section.page_width, section.page_height = Mm(210), Mm(297)
    for side in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
        setattr(section, side, Mm(20))
    normal = doc.styles["Normal"]
    normal.font.name = FONT
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
    normal.font.size = Pt(12)

    lines = markdown.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        if line.startswith("```"):
            i += 1
            while i < len(lines) and not lines[i].startswith("```"):
                p = doc.add_paragraph()
                spaced(p)
                p.paragraph_format.left_indent = Mm(6)
                style_run(p.add_run(lines[i]), italic=True)
                i += 1
            i += 1
            continue
        heading = re.match(r"^(#{1,6}) (.*)$", line)
        if heading:
            p = doc.add_paragraph()
            spaced(p)
            p.paragraph_format.keep_with_next = True
            if len(heading[1]) == 1:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            add_inline(p, heading[2], bold=True)
            i += 1
            continue
        image = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)\s*$", line)
        if image:
            path = SOURCE.parent / image[2]
            width = Mm(90)
            if path.suffix.lower() == ".svg":
                # Word cannot take SVG from python-docx: render it once at print resolution.
                rendered = Path(tempfile.mkdtemp()) / (path.stem + ".png")
                pymupdf.open(path)[0].get_pixmap(dpi=200).save(rendered)
                path, width = rendered, Mm(170)
            elif path.suffix.lower() != ".png":
                raise ValueError(f"unsupported figure type: {path}")
            doc.add_picture(str(path), width=width)
            doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
            i += 1
            continue
        if line.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            rows = [rows[0]] + rows[2:]
            table = doc.add_table(rows=len(rows), cols=len(rows[0]))
            table.style = "Table Grid"
            for r, row in enumerate(rows):
                for c, cell in enumerate(row):
                    p = table.cell(r, c).paragraphs[0]
                    spaced(p, after=0)
                    add_inline(p, cell, bold=(r == 0))
            continue
        if line.startswith("- "):
            items = []
            while i < len(lines) and lines[i].strip():
                if lines[i].startswith("- "):
                    items.append(lines[i][2:])
                else:
                    items[-1] += " " + lines[i].strip()
                i += 1
            for item in items:
                p = doc.add_paragraph(style="List Bullet")
                spaced(p, after=0)
                add_inline(p, item)
            continue
        para = []
        while i < len(lines) and lines[i].strip() and not re.match(r"^(#|```|\||- |!\[)", lines[i]):
            para.append(lines[i])
            i += 1
        p = doc.add_paragraph()
        spaced(p)
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        add_inline(p, " ".join(para))

    out = ROOT / "dist-docs" / f"{name}.docx"
    out.parent.mkdir(exist_ok=True)
    doc.save(out)
    print(f"{out.relative_to(ROOT)}: built (page count is checked on the PDF; open the file to edit)")
    return out


if __name__ == "__main__":
    sys.exit(0 if build() else 1)
