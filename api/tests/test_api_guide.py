# SPDX-License-Identifier: GPL-3.0-or-later
import json
import re
from io import BytesIO
from pathlib import Path
from typing import Any
from urllib.request import Request

from wildfirebg_api.worker import Worker


def test_python_guide_examples_run_as_written(
    setup: Any, payload: Any, tmp_path: Path, monkeypatch: Any
) -> None:
    client, service, engine = setup
    guide = (Path(__file__).parents[2] / "docs/api-guide.md").read_text(encoding="utf-8")
    examples = re.findall(r"```python\n(.*?)```", guide, re.DOTALL)
    assert len(examples) == 3
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("BASE_URL", str(client.base_url).rstrip("/"))
    monkeypatch.setenv("LANDSCAPE_ID", payload["landscape_id"])
    monkeypatch.setenv("LAT", str(payload["ignition"]["lat"]))
    monkeypatch.setenv("LON", str(payload["ignition"]["lon"]))

    def local_urlopen(request: str | Request, timeout: float) -> BytesIO:
        assert timeout == 30
        if isinstance(request, Request):
            response = client.request(
                request.get_method(),
                request.full_url,
                content=request.data,
                headers=dict(request.header_items()),
            )
        else:
            if "/v1/runs/" in request:
                Worker(service.queue, engine, service.landscapes, service.settings).once()
            response = client.get(request)
        assert response.is_success, response.text
        return BytesIO(response.content)

    monkeypatch.setattr("urllib.request.urlopen", local_urlopen)
    for example in examples:
        exec(compile(example, "docs/api-guide.md", "exec"), {})
    submission = json.loads((tmp_path / "submission.json").read_text())
    assert service.queue.get(submission["id"])["state"] == "succeeded"
    assert (tmp_path / "burn_probability.tif").read_bytes() == service.queue.output(
        submission["id"], "burn_probability.tif"
    )
