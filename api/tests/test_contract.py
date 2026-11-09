# SPDX-License-Identifier: GPL-3.0-or-later
import re
from pathlib import Path
from typing import Any


def test_contract(setup: Any) -> None:
    contract = (Path(__file__).parents[2] / "docs/api.md").read_text()
    schema = setup[0].get("/openapi.json").json()
    operations = {(verb.upper(), path) for path, ops in schema["paths"].items() for verb in ops}
    documented = set(re.findall(r"`(GET|POST) (/v1/[^` ]+)`", contract))
    assert operations == documented
    codes = set(re.findall(r"`([a-z_]+)`", contract.split("## Error codes (stable)")[1]))
    assert set(schema["components"]["schemas"]["ErrorCode"]["enum"]) == codes
    for ops in schema["paths"].values():
        for op in ops.values():
            assert "503" in op["responses"]
    assert schema["paths"]["/v1/runs"]["post"]["responses"]["202"]
    for model in ("LandscapeInfo", "Grid"):
        assert schema["components"]["schemas"][model]["properties"]["bounds"]["readOnly"]
    assert set(schema["components"]["schemas"]["Bounds"]["required"]) == {
        "south",
        "west",
        "north",
        "east",
    }
