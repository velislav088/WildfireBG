# SPDX-License-Identifier: GPL-3.0-or-later
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import private_fields  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]


class PrivateFieldsTest(unittest.TestCase):
    def test_fill_and_todo_marker(self):
        self.assertEqual(private_fields.fill("{{a}} и {{b}}", {"a": "x"}), "x и [TODO: b]")

    def test_fill_tree_keeps_json_valid(self):
        tree = {"t": ["{{a}}", {"n": "{{a}}"}], "k": 3}
        filled = private_fields.fill_tree(tree, {"a": 'quote " and \\ slash'})
        self.assertEqual(json.loads(json.dumps(filled))["t"][1]["n"], 'quote " and \\ slash')
        self.assertEqual(filled["k"], 3)

    def test_example_covers_every_placeholder(self):
        example = json.loads((ROOT / "docs/report/bg/contacts.example.json").read_text(encoding="utf-8"))
        sources = ["docs/report/bg/report.md", "docs/presentation/deck/copy.bg.json",
                   "docs/presentation/speaker-script.bg.md"]
        used = set()
        for rel in sources:
            used |= set(private_fields.PLACEHOLDER.findall((ROOT / rel).read_text(encoding="utf-8")))
        used.discard("project_name")
        self.assertEqual(sorted(used - set(example)), [])


if __name__ == "__main__":
    unittest.main()
