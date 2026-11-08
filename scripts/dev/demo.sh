#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
set -euo pipefail
repository="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
python_path="$repository/api/.venv/bin/python"
if [[ ! -x "$python_path" ]]; then
  echo 'Missing api/.venv. Follow docs/runbook.md prerequisites first.' >&2
  exit 1
fi
exec "$python_path" "$repository/scripts/dev/local_stack.py" "${@:-start}"
