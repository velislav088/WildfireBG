#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Verify that every tracked source file carries the GPL-3.0-or-later SPDX header
# within its first five lines. See CONTRIBUTING.md (Ground rules).

set -euo pipefail

expected='SPDX-License-Identifier: GPL-3.0-or-later'
failed=0

# Source files only. Config, docs and generated files are excluded on purpose.
mapfile -t files < <(git ls-files \
  '*.cpp' '*.cc' '*.h' '*.hpp' '*.cu' '*.cuh' \
  '*.py' '*.ts' '*.tsx' '*.js' '*.jsx' '*.sh' ':!:web/dist/*' ':!:**/node_modules/*')

for f in "${files[@]}"; do
  [[ -f "$f" ]] || continue
  if ! head -n 5 "$f" | grep -qF "$expected"; then
    echo "::error file=$f::Missing SPDX header: $expected"
    failed=1
  fi
done

if [[ "$failed" -ne 0 ]]; then
  exit 1
fi
echo "SPDX headers present in ${#files[@]} source files."
