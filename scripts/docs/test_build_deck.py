# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for build_deck.py (T-091): one offline file under 5 MB with every baked file and slide."""

import json
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_deck  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "dist-docs/deck-data"
pytestmark = pytest.mark.skipif(not (DATA / "meta.json").exists(), reason="run bake_deck_data.py first")


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    out = tmp_path_factory.mktemp("deck") / "deck.html"
    build_deck.build(DATA, out)
    return out.read_text(encoding="utf-8"), out


def test_output_is_one_file_under_five_megabytes(built):
    _html, out = built
    assert out.stat().st_size <= 5 * 1024 * 1024


def test_no_external_resource_is_referenced(built):
    html, _out = built
    assert not re.search(r"""(?:src|href)\s*=\s*["']?https?:""", html)
    assert not re.search(r"""url\(\s*["']?https?:""", html)
    assert "@import" not in html


def test_every_baked_file_is_inlined(built):
    html, _out = built
    names = sorted(p.name for p in DATA.iterdir() if p.is_file())
    assert sorted(re.findall(r'id="data:([^"]+)"', html)) == names


def test_copy_is_inlined_with_the_project_name(built):
    html, _out = built
    name = json.loads((ROOT / "docs/report/bg/project.json").read_text(encoding="utf-8"))["name"]
    copy = re.search(r'<script type="application/json" id="copy">(.*?)</script>', html, re.S).group(1)
    assert "{name}" not in copy
    assert f"<title>{name}" in html


def test_tokens_and_placeholders_are_replaced(built):
    html, _out = built
    assert "--sage-1:" in html
    assert "<!-- @" not in html


def test_the_qr_code_is_inlined(built):
    html, _out = built
    assert 'id="asset:qr-github"' in html


def test_scripts_keep_their_template_literals(built):
    html, _out = built
    assert "var(${name})" in html  # lib/raster.js; only the copy and the template get the project name
