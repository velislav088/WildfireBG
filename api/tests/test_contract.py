# SPDX-License-Identifier: GPL-3.0-or-later
import re
from pathlib import Path
from typing import Any


def http_operations(schema: dict) -> dict[tuple[str, str], dict]:
    methods = {"get", "put", "post", "delete", "patch", "head", "options"}
    return {
        (verb.upper(), path): operation
        for path, ops in schema["paths"].items()
        for verb, operation in ops.items()
        if verb in methods
    }


def assert_contract_routes(contract: str, schema: dict) -> None:
    operations = set(http_operations(schema))
    headings = "\n".join(re.findall(r"^### .*", contract, re.MULTILINE))
    documented = set(re.findall(r"`([A-Z]+) (/v1/[^` ]+)`", headings))
    assert operations == documented, (
        f"Undocumented: {sorted(operations - documented)}; "
        f"Unimplemented: {sorted(documented - operations)}"
    )


def assert_service_unavailable_responses(schema: dict) -> None:
    for operation in http_operations(schema).values():
        assert "503" in operation["responses"]


def test_contract(setup: Any) -> None:
    contract = (Path(__file__).parents[2] / "docs/api.md").read_text(encoding="utf-8")
    schema = setup[0].get("/openapi.json").json()
    assert_contract_routes(contract, schema)
    codes = set(re.findall(r"`([a-z_]+)`", contract.split("## Error codes (stable)")[1]))
    assert set(schema["components"]["schemas"]["ErrorCode"]["enum"]) == codes
    assert_service_unavailable_responses(schema)
    assert schema["paths"]["/v1/runs"]["post"]["responses"]["202"]
    for model in ("LandscapeInfo", "Grid"):
        assert schema["components"]["schemas"][model]["properties"]["bounds"]["readOnly"]
    assert set(schema["components"]["schemas"]["Bounds"]["required"]) == {
        "south",
        "west",
        "north",
        "east",
    }
