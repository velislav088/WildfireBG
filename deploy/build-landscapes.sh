#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
set -euo pipefail
deploy=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
# Existing verified rasters are reused. A mismatch stops; pins are never rewritten.
bash "$deploy/compose.sh" run --rm --no-deps landscapes python deploy/landscapes.py --all "$@"
