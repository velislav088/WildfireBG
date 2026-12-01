# SPDX-License-Identifier: GPL-3.0-or-later
"""Generate rasters in staging; install only after checking committed pins."""

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def verify(directory: Path, manifest: Path) -> None:
    checksums = json.loads(manifest.read_text())["checksums"]
    for name in ("elevation.tif", "fuel.tif"):
        path = directory / name
        digest = None
        if path.is_file():
            with path.open("rb") as stream:
                digest = hashlib.file_digest(stream, "sha256").hexdigest()
        if digest != checksums[name]:
            raise ValueError(
                f"landscape checksum mismatch: {directory.name}/{name}; copy verified rasters from another host"
            )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--all", action="store_true")
    parser.add_argument("--verify-only", action="store_true")
    args = parser.parse_args()
    destination = Path(os.environ.get("WILDFIRE_LANDSCAPES_DIR", "/landscapes"))
    destination.mkdir(parents=True, exist_ok=True)
    names = ("synthetic-01", "kresna") if args.all else ("synthetic-01",)
    for name in names:
        pin = (
            ROOT
            / ("data/synthetic" if name == "synthetic-01" else "data/landscapes")
            / name
            / "manifest.json"
        )
        target = destination / name
        if args.verify_only or target.exists():
            verify(target, pin)
            if not args.verify_only:
                shutil.copyfile(pin, target / "manifest.json")
            continue
        with tempfile.TemporaryDirectory(dir=destination) as temp:
            staged = Path(temp) / name
            command = [
                sys.executable,
                str(
                    ROOT
                    / "scripts/data"
                    / (
                        "make_synthetic_landscape.py"
                        if name == "synthetic-01"
                        else "make_bulgaria_landscape.py"
                    )
                ),
            ]
            command += (
                ["--seed", "7", "--size", "512"]
                if name == "synthetic-01"
                else ["--tile", "kresna"]
            )
            subprocess.run([*command, "--out", str(staged)], cwd=ROOT, check=True)
            verify(staged, pin)
            shutil.copyfile(pin, staged / "manifest.json")
            staged.rename(target)
    # Containers run as the dedicated runtime user; no host directories are changed.
    runs = Path("/runs")
    if runs.exists() and hasattr(os, "chown") and os.getuid() == 0:
        os.chown(runs, 10001, 10001)


if __name__ == "__main__":
    main()
