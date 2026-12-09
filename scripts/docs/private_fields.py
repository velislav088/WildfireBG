# SPDX-License-Identifier: GPL-3.0-or-later
"""Personal fields for the deck and the documents, kept out of the public repository.

Names, school, town, class, the mentor's position, phone numbers and e-mail addresses are never
committed. The sources hold `{{key}}` placeholders; the builders fill them from the untracked
docs/report/bg/contacts.local.json (shape in contacts.example.json) or from the file named by
WILDFIRE_DOC_CONTACTS. A key the file does not hold stays visible as a `[TODO: key]` marker.
"""

import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PLACEHOLDER = re.compile(r"\{\{(\w+)\}\}")


def contacts_path() -> Path:
    return Path(os.environ.get("WILDFIRE_DOC_CONTACTS") or ROOT / "docs/report/bg/contacts.local.json")


def read_contacts() -> dict:
    path = contacts_path()
    if not path.exists():
        print(f"no contacts file at {path}: personal fields stay as [TODO] markers")
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def fill(text: str, contacts: dict) -> str:
    return PLACEHOLDER.sub(lambda m: contacts.get(m[1], f"[TODO: {m[1]}]"), text)


def fill_tree(value, contacts: dict):
    """Fill every string inside parsed JSON, so a value can never break the JSON around it."""
    if isinstance(value, str):
        return fill(value, contacts)
    if isinstance(value, list):
        return [fill_tree(item, contacts) for item in value]
    if isinstance(value, dict):
        return {key: fill_tree(item, contacts) for key, item in value.items()}
    return value
