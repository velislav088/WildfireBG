# Using the API

The v1 REST API submits an ensemble simulation, reports its state and returns
georeferenced GeoTIFF outputs. Results are unvalidated educational scenarios,
not forecasts. The authoritative payloads and errors are in [the contract](api.md).

Caddy routes the API's generated schema at `/openapi.json`, Swagger UI at `/docs`,
its OAuth redirect at `/docs/oauth2-redirect`, and ReDoc at `/redoc` on the same
origin as the web app. Verify that the interactive pages load their JavaScript
and CSS in a browser after deployment.

## Before the examples

Set `BASE_URL` in your shell to the site's HTTPS origin, without a trailing slash.
Do not put the deployment address in a committed file. The shell examples use
POSIX shell, curl and jq; Python examples use Python 3 and its standard library.

Use the map to choose a burnable ignition within a listed landscape. Set
`LANDSCAPE_ID`, `LAT` and `LON` in your environment to that selection. An envelope
centre is not guaranteed burnable. Start with the small ensemble below; each
new submission consumes the shared rate allowance. Run either the curl or Python
version of a submission, to avoid creating two separate runs.

## 1. Discover available landscapes

```sh
curl --fail-with-body --silent --show-error "$BASE_URL/v1/landscapes" | jq .
```

```python
import json
import os
from urllib.request import urlopen

base = os.environ["BASE_URL"].rstrip("/")
with urlopen(base + "/v1/landscapes", timeout=30) as response:
    print(json.dumps(json.load(response), indent=2, ensure_ascii=False))
```

The response supplies landscape ids, cell sizes and geographic envelopes. It
does not promise that every point in an envelope is burnable.

## 2. Submit a run

Wind is the direction **toward** which it blows, clockwise from north. This
example uses 6 m/s toward 225 degrees, 100 members and 100 simulation steps.
The server chooses the seed; production clients do not send one.

```sh
jq -n --arg id "$LANDSCAPE_ID" --argjson lat "$LAT" --argjson lon "$LON" \
  '{landscape_id:$id,ignition:{lat:$lat,lon:$lon},
    wind:{speed_ms:6,toward_deg:225},ensemble_size:100,max_steps:100}' > request.json || exit 1
curl --fail-with-body --silent --show-error \
  -H 'Content-Type: application/json' --data-binary @request.json \
  "$BASE_URL/v1/runs" > submission.json || exit 1
RUN_ID=$(jq -er '.id | strings | select(length > 0)' submission.json) || {
  echo "No run ID in submission.json" >&2
  exit 1
}
export RUN_ID
```

```python
import json
import os
from pathlib import Path
from urllib.request import Request, urlopen

base = os.environ["BASE_URL"].rstrip("/")
payload = {
    "landscape_id": os.environ["LANDSCAPE_ID"],
    "ignition": {"lat": float(os.environ["LAT"]), "lon": float(os.environ["LON"])},
    "wind": {"speed_ms": 6, "toward_deg": 225},
    "ensemble_size": 100,
    "max_steps": 100,
}
request = Request(base + "/v1/runs", data=json.dumps(payload).encode(),
                  headers={"Content-Type": "application/json"}, method="POST")
with urlopen(request, timeout=30) as response:
    submission = json.load(response)
Path("submission.json").write_text(json.dumps(submission), encoding="utf-8")
print(submission["id"])
```

Expected status is 202. Preserve `submission.json` for the next example. An
`Idempotency-Key` can make uncertain network retries safe for 24 hours: reuse
the same key and payload only for the same intended run. Never blindly retry
a POST without one. See the contract for conflict and expiry semantics.

## 3. Poll, then download the result

The shell example polls at most 150 times, two seconds apart (about five minutes
when requests finish quickly), with a 30-second limit per request. The Python
example uses a five-minute polling window with a 30-second limit per request.
A failed or expired run is terminal; a completed HTTP request is not evidence
that the simulation succeeded.

```sh
(
  RUN_ID=$(jq -er '.id | strings | select(length > 0)' submission.json) || {
    echo "No run ID in submission.json" >&2
    exit 1
  }
  state=queued
  for attempt in $(seq 1 150); do
    curl --fail-with-body --silent --show-error --max-time 30 \
      "$BASE_URL/v1/runs/$RUN_ID" > metadata.json || exit 1
    state=$(jq -er .state metadata.json) || exit 1
    case "$state" in succeeded|failed|expired) break ;; esac
    sleep 2
  done
  if [ "$state" != succeeded ]; then
    echo "No result downloaded; final state: $state" >&2
    exit 1
  fi

  download=$(mktemp ./burn_probability.tif.XXXXXX) || exit 1
  trap 'rm -f "$download"' 0
  status=$(curl --fail --silent --show-error --max-time 30 \
    --output "$download" --write-out '%{http_code}' \
    "$BASE_URL/v1/runs/$RUN_ID/burn_probability.tif") || exit 1
  case "$status" in
    2??) mv -f "$download" burn_probability.tif ;;
    *) echo "Download returned HTTP $status" >&2; exit 1 ;;
  esac
)
```

```python
import json
import os
import time
from pathlib import Path
from urllib.request import urlopen

base = os.environ["BASE_URL"].rstrip("/")
run_id = json.loads(Path("submission.json").read_text(encoding="utf-8"))["id"]
deadline = time.monotonic() + 300
while time.monotonic() < deadline:
    with urlopen(base + "/v1/runs/" + run_id, timeout=30) as response:
        metadata = json.load(response)
    if metadata["state"] == "succeeded":
        with urlopen(base + "/v1/runs/" + run_id + "/burn_probability.tif",
                     timeout=30) as response:
            Path("burn_probability.tif").write_bytes(response.read())
        break
    if metadata["state"] in {"failed", "expired"}:
        raise RuntimeError(metadata)
    time.sleep(2)
else:
    raise TimeoutError("Run did not finish within five minutes")
```

Open the downloaded file in QGIS with **Layer → Add Layer → Add Raster Layer**.
Inspect its CRS and extent; style band 1 from 0 to 1. Values are the fraction of
ensemble members in which each cell burned. They are not real-world probabilities.
QGIS screenshot evidence is pending an actual deployed run; no screenshot is
claimed by these instructions. The optional arrival-time output uses simulation
steps and `-1` for never-burned cells, as the contract specifies.

## Limits, errors and versions

- At most 2000 ensemble members, 1000 steps and 30 m/s wind. Operators may lower
  configured limits. Grid size and available landscapes are deployment limits.
- The default is 30 submissions per client per rolling hour. `429 rate_limited`
  includes `Retry-After`; respect it. Invalid ignition points return a stable
  error code. Do not retry them unchanged.
- Errors use `{"error":{"code":"...","message":"...","details":{}}}`.
  Inspect the HTTP status and `error.code`; do not parse English messages.
- Outputs normally expire after 168 hours, configurable by the operator. Download
  evidence before expiry; metadata can then report `expired`.
- `/v1` is the HTTP contract version. The run manifest records the engine version
  in `engine_version` and the SHA-256 digest of the model configuration in
  `config_sha256`. Contract changes need an accepted ADR. Clients should tolerate
  documented optional fields and retain reproducibility metadata.

## Deployment and verification remaining

Verify JSON content at `/openapi.json`, load `/docs` in a browser, run all three
examples against the supplied origin, and record one QGIS screenshot with the
run's public metadata. These deployment checks remain outstanding.
