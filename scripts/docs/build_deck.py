# SPDX-License-Identifier: GPL-3.0-or-later
"""Build the motion deck (T-091) into one offline file: dist-docs/deck.html.

Inlines the app's tokens (web/src/tokens.css), the deck's styles and scripts
(docs/presentation/deck/), the copy (copy.bg.json, with {name} filled from
docs/report/bg/project.json) and every baked data file (gzip, then base64; the deck decodes them with
DecompressionStream). The result needs no server and no network.

    python scripts/docs/build_deck.py [--data dist-docs/deck-data] [--out dist-docs/deck.html]
"""

import argparse
import base64
import gzip
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "docs/presentation/deck"


def project_name() -> str:
    return json.loads((ROOT / "docs/report/bg/project.json").read_text(encoding="utf-8"))["name"]


def _script_safe(text: str) -> str:
    return text.replace("</", "<\\/")


def script_files() -> list:
    """Libraries, the runtime, the overlays, then the slides, in a fixed order."""
    files = sorted((SRC / "lib").glob("*.js")) + [SRC / "runtime.js"]
    files += [SRC / name for name in ("speaker.js", "sim.js") if (SRC / name).exists()]
    files += sorted((SRC / "slides").glob("*.js"))
    return files


def build(data: Path, out: Path) -> Path:
    name = project_name()
    html = (SRC / "index.html").read_text(encoding="utf-8").replace("{name}", name)
    tokens = (ROOT / "web/src/tokens.css").read_text(encoding="utf-8")
    css = (SRC / "deck.css").read_text(encoding="utf-8")
    copy = json.loads((SRC / "copy.bg.json").read_text(encoding="utf-8").replace("{name}", name))

    blobs = []
    for path in sorted(p for p in data.iterdir() if p.is_file()):
        packed = base64.b64encode(gzip.compress(path.read_bytes(), compresslevel=9, mtime=0)).decode("ascii")
        blobs.append(f'<script type="application/octet-stream" id="data:{path.name}">{packed}</script>')

    scripts = []
    for path in script_files():
        scripts.append(f"<script>/* {path.relative_to(ROOT).as_posix()} */\n{_script_safe(path.read_text(encoding='utf-8'))}</script>")
    model = (SRC / "lib/model.js").read_text(encoding="utf-8")  # workers run the browser copy of the model
    for path in sorted(SRC.glob("*.worker.js")):
        source = model + "\n" + path.read_text(encoding="utf-8")
        scripts.append(f'<script type="text/plain" id="worker:{path.stem}">{_script_safe(source)}</script>')
    qr = (ROOT / "docs/brochure/qr-github.svg").read_text(encoding="utf-8")
    scripts.append(f'<template id="asset:qr-github">{qr}</template>')
    scripts.append("<script>Deck.start();</script>")

    replacements = {
        "<!-- @tokens -->": tokens,
        "<!-- @css -->": css,
        "<!-- @copy -->": f'<script type="application/json" id="copy">{_script_safe(json.dumps(copy, ensure_ascii=False))}</script>',
        "<!-- @data -->": "\n".join(blobs),
        "<!-- @scripts -->": "\n".join(scripts),
    }
    for marker, value in replacements.items():
        html = html.replace(marker, value)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--data", type=Path, default=ROOT / "dist-docs/deck-data")
    parser.add_argument("--out", type=Path, default=ROOT / "dist-docs/deck.html")
    args = parser.parse_args()
    path = build(args.data, args.out)
    print(f"wrote {path} ({path.stat().st_size / 1024 / 1024:.2f} MB)")
