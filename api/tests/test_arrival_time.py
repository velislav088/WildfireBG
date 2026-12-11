# SPDX-License-Identifier: GPL-3.0-or-later
"""The arrival-time raster in the API (T-052, ADR-0024)."""

import io
from typing import Any

import numpy as np
import rasterio

from wildfirebg_api.worker import OPTIONAL_OUTPUT_NAMES, OUTPUT_NAMES, Worker


def run_worker(setup: Any) -> None:
    _, service, engine = setup
    assert Worker(service.queue, engine, service.landscapes, service.settings).once()


def submit(setup: Any, payload: Any, *, arrival: bool) -> str:
    client, _, engine = setup
    engine.arrival = arrival
    run_id = client.post("/v1/runs", json=payload).json()["id"]
    run_worker(setup)
    return run_id


def test_the_optional_name_is_fixed_and_apart_from_the_required_ones() -> None:
    assert OPTIONAL_OUTPUT_NAMES == ("arrival_time_mean.tif",)
    assert OUTPUT_NAMES == ("burn_probability.tif", "run_manifest.json")


def test_a_run_with_the_file_offers_it_in_the_result_and_serves_it(
    setup: Any, payload: Any
) -> None:
    client, service, _ = setup
    run_id = submit(setup, payload, arrival=True)
    assert client.get(f"/v1/runs/{run_id}").json()["state"] == "succeeded"
    assert service.queue.has_output(run_id, "arrival_time_mean.tif")
    result = client.get(f"/v1/runs/{run_id}/result").json()
    assert result["arrival_time_url"] == f"/v1/runs/{run_id}/arrival_time.tif"
    assert result["burn_probability_url"] and result["manifest_url"]
    response = client.get(result["arrival_time_url"])
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/tiff"
    with rasterio.open(io.BytesIO(response.content)) as raster:
        values = raster.read(1)
        nodata = raster.nodata
    assert values.dtype == np.float32
    assert values.min() == -1.0  # the no-data value of ADR-0021
    assert nodata == -1.0  # tagged as no data, as the engine writes it
    assert values[1, 1] == 0.0  # the ignition cell


def test_a_run_without_the_file_still_succeeds_and_the_field_is_absent(
    setup: Any, payload: Any
) -> None:
    client, service, _ = setup
    run_id = submit(setup, payload, arrival=False)
    assert client.get(f"/v1/runs/{run_id}").json()["state"] == "succeeded"
    assert not service.queue.has_output(run_id, "arrival_time_mean.tif")
    result = client.get(f"/v1/runs/{run_id}/result").json()
    assert "arrival_time_url" not in result  # absent, not null
    response = client.get(f"/v1/runs/{run_id}/arrival_time.tif")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "run_not_found"


def test_a_run_that_has_not_succeeded_answers_run_not_ready(setup: Any, payload: Any) -> None:
    client, _, _ = setup
    run_id = client.post("/v1/runs", json=payload).json()["id"]
    response = client.get(f"/v1/runs/{run_id}/arrival_time.tif")
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "run_not_ready"


def test_a_failed_run_answers_run_not_ready(setup: Any, payload: Any) -> None:
    client, _, engine = setup
    engine.exit_code = 3
    run_id = client.post("/v1/runs", json=payload).json()["id"]
    run_worker(setup)
    assert client.get(f"/v1/runs/{run_id}").json()["state"] == "failed"
    assert client.get(f"/v1/runs/{run_id}/arrival_time.tif").status_code == 409


def test_an_unknown_or_malformed_run_is_not_found(setup: Any) -> None:
    client, _, _ = setup
    for run_id in ("run_" + "0" * 32, "not-a-run"):
        response = client.get(f"/v1/runs/{run_id}/arrival_time.tif")
        assert response.status_code == 404
        assert response.json()["error"]["code"] == "run_not_found"


def test_the_arrival_file_is_removed_with_the_other_outputs_on_expiry(
    setup: Any, payload: Any
) -> None:
    client, service, _ = setup
    run_id = submit(setup, payload, arrival=True)
    with service.queue.connect() as conn:
        conn.execute(
            "UPDATE runs SET finished_at = CURRENT_TIMESTAMP - interval '30 days' WHERE id = %s",
            (run_id,),
        )
    assert service.queue.expire_outputs(168) == 1
    assert not service.queue.has_output(run_id, "arrival_time_mean.tif")
    assert client.get(f"/v1/runs/{run_id}/arrival_time.tif").status_code == 409


def test_the_openapi_description_lists_the_route(setup: Any) -> None:
    client, _, _ = setup
    schema = client.get("/openapi.json").json()
    operation = schema["paths"]["/v1/runs/{id}/arrival_time.tif"]["get"]
    assert "image/tiff" in operation["responses"]["200"]["content"]
    properties = schema["components"]["schemas"]["RunResult"]["properties"]
    required = schema["components"]["schemas"]["RunResult"]["required"]
    assert "arrival_time_url" in properties
    assert "arrival_time_url" not in required


def test_an_arrival_file_larger_than_the_limit_fails_the_run(setup: Any, payload: Any) -> None:
    client, service, engine = setup
    engine.arrival = True
    service.settings.max_output_bytes = 4096  # the required outputs of the fixture are far smaller
    original = engine.run

    def oversized_arrival(
        request: Any, landscape_dir: Any, out_dir: Any, max_steps: Any = None
    ) -> Any:
        result = original(request, landscape_dir, out_dir, max_steps)
        with (out_dir / "arrival_time_mean.tif").open("ab") as handle:
            handle.write(b"\0" * 5000)
        return result

    engine.run = oversized_arrival
    run_id = client.post("/v1/runs", json=payload).json()["id"]
    run_worker(setup)
    run = client.get(f"/v1/runs/{run_id}").json()
    assert run["state"] == "failed"
    assert run["error"]["code"] == "engine_error"
    for name in (*OUTPUT_NAMES, *OPTIONAL_OUTPUT_NAMES):
        assert not service.queue.has_output(run_id, name)
