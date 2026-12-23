#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Compare pre-arrival and current CLI probability bytes on the same device.

Build the old binary from the accepted contract commit (before engine implementation).
Never rebuild that tree from the new source. CUDA replay requires a visible device.
Both binaries run config/spread_model-0.3.yaml: the old one reads only schema 1.
"""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile


def main():
    repo = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--old-engine", type=Path, required=True)
    parser.add_argument("--new-engine", type=Path, required=True)
    parser.add_argument("--device", choices=("cpu", "cuda"), required=True)
    args = parser.parse_args()
    hashes = {}
    with tempfile.TemporaryDirectory(prefix="wildfire-probability-baseline-") as root:
        for name, engine in (("old", args.old_engine), ("new", args.new_engine)):
            out = Path(root) / name
            out.mkdir()
            subprocess.run([str(engine.resolve()), "run", "--config", str(repo / "config/spread_model-0.3.yaml"),
                            "--request", str(repo / "sim/tests/fixtures/request_small.json"),
                            "--landscape", str(repo / "sim/tests/fixtures/landscape_small"),
                            "--out", str(out), "--device", args.device], check=True, capture_output=True, timeout=1800)
            hashes[name] = hashlib.sha256((out / "burn_probability.tif").read_bytes()).hexdigest()
    print(json.dumps({"device": args.device, **hashes, "identical": hashes["old"] == hashes["new"]}))
    return 0 if hashes["old"] == hashes["new"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
