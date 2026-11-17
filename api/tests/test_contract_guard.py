# SPDX-License-Identifier: GPL-3.0-or-later
from copy import deepcopy
from pathlib import Path

import pytest
from test_contract import assert_contract_routes

from wildfirebg_api.main import create_app


@pytest.fixture
def contract_schema() -> tuple[str, dict]:
    return (Path(__file__).parents[2] / "docs/api.md").read_text(), create_app().openapi()


@pytest.mark.parametrize("mutation", ["missing", "extra", "method"])
def test_route_drift_is_rejected(contract_schema: tuple[str, dict], mutation: str) -> None:
    contract, original = contract_schema
    schema = deepcopy(original)
    if mutation == "missing":
        del schema["paths"]["/v1/health"]
    elif mutation == "extra":
        schema["paths"]["/v1/undocumented"] = {"get": {}}
    else:
        schema["paths"]["/v1/health"]["put"] = schema["paths"]["/v1/health"].pop("get")
    with pytest.raises(AssertionError, match="(Undocumented|Unimplemented)"):
        assert_contract_routes(contract, schema)


def test_prose_mentions_are_not_endpoint_definitions(contract_schema: tuple[str, dict]) -> None:
    contract, schema = contract_schema
    assert_contract_routes(contract + "\nAn example of a future `GET /v1/example`.\n", schema)


def test_openapi_path_metadata_is_not_an_operation(contract_schema: tuple[str, dict]) -> None:
    contract, schema = contract_schema
    schema["paths"]["/v1/health"]["parameters"] = []
    assert_contract_routes(contract, schema)
