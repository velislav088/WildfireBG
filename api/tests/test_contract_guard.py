# SPDX-License-Identifier: GPL-3.0-or-later
from copy import deepcopy
from pathlib import Path

import pytest
from test_contract import assert_contract_routes, assert_service_unavailable_responses

from wildfirebg_api.main import create_app


@pytest.fixture
def contract_schema() -> tuple[str, dict]:
    contract = (Path(__file__).parents[2] / "docs/api.md").read_text(encoding="utf-8")
    return contract, create_app().openapi()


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


def test_contract_checks_accept_openapi_path_metadata(contract_schema: tuple[str, dict]) -> None:
    contract, schema = contract_schema
    schema["paths"]["/v1/health"]["parameters"] = []
    assert_contract_routes(contract, schema)
    assert_service_unavailable_responses(schema)
