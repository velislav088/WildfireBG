#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
set -euo pipefail

unit=wildfirebg-worker.service
config_dir="$HOME/.config/wildfirebg"
env_file="$config_dir/worker.env"
unit_dir="$HOME/.config/systemd/user"
venv="$HOME/.local/share/wildfirebg/venv"
python="$venv/bin/python"
state_dir="$HOME/.local/state/wildfirebg"
landscapes="$state_dir/landscapes"
build_dir="$state_dir/build-sm75"
cuda="$HOME/cuda-12.9"

fail() {
  printf '%s\n' "$*" >&2
  exit 1
}

configured() {
  local assignment='^[[:blank:]]*WILDFIRE_DATABASE_URL[[:blank:]]*='
  [[ -f "$env_file" ]] &&
    grep -Eq "${assignment}[[:blank:]]*[^[:blank:]]" "$env_file" &&
    ! grep -Eq "${assignment}.*(REPLACE_WORKER_PASSWORD|REPLACE_TAILNET_ADDRESS)" "$env_file"
}

status() {
  systemctl --user status --no-pager --lines=0 "$unit" || true
  journalctl --user --unit "$unit" --lines=15 --no-pager || true
  # For the probe, use systemd's EnvironmentFile parser and keep the URI out of arguments.
  if ! configured; then
    printf 'PostgreSQL login unchecked. Configure %s first.\n' "$env_file"
  elif [[ ! -x "$python" ]]; then
    printf 'PostgreSQL login unchecked. Install the worker venv first.\n'
  elif systemd-run --user --quiet --collect --wait --pipe \
    --property="EnvironmentFile=$env_file" --property=RuntimeMaxSec=10s \
    "$python" -c '
import os
import sys

from wildfirebg_api.queue import Queue

with Queue(os.environ["WILDFIRE_DATABASE_URL"]).connect() as conn:
    role = conn.execute("SELECT current_user AS role").fetchone()["role"]
sys.exit(role != "wildfire_worker")
' </dev/null >/dev/null 2>&1; then
    printf 'PostgreSQL accepts the wildfire_worker login.\n'
  else
    printf 'PostgreSQL login check failed for wildfire_worker. Check the tailnet bind and credentials.\n'
  fi
}

if (( $# > 1 )); then
  fail "Usage: bash deploy/worker/install.sh [--start | --status | --uninstall]"
fi
case "${1:-}" in
  --status) status; exit 0 ;;
  --uninstall)
    if [[ -f "$unit_dir/$unit" ]]; then
      systemctl --user disable --now "$unit"
      rm -- "$unit_dir/$unit"
      systemctl --user daemon-reload
    fi
    printf 'Worker unit removed. Configuration, venv, build and data retained.\n'
    exit 0
    ;;
  -h|--help)
    printf 'Usage: bash deploy/worker/install.sh [--start | --status | --uninstall]\n'
    exit 0
    ;;
  ""|--start) ;;
  *) fail "Usage: bash deploy/worker/install.sh [--start | --status | --uninstall]" ;;
esac

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
repo="$(cd -- "$script_dir/../.." && pwd -P)"

if [[ ! -e "$env_file" && ! -L "$env_file" ]]; then
  install -d -m 700 "$config_dir"
  (umask 077; set -o noclobber; cat "$script_dir/worker.env.example" > "$env_file")
  printf 'Created %s. Fill in the worker connection details there.\n' "$env_file"
fi
[[ -f "$env_file" && ! -L "$env_file" ]] || fail "Expected a regular file at $env_file."
if [[ "${1:-}" == --start ]] && ! configured; then
  fail "Replace the placeholders in $env_file before using --start."
fi
chmod 600 "$env_file"

[[ "$repo" -ef "$HOME/WildfireBG" ]] || fail 'Run the installer from the checkout at ~/WildfireBG.'

kresna_dir="$landscapes/kresna"
kresna_source="$repo/data/landscapes/kresna"
for raster in elevation.tif fuel.tif; do
  if [[ ! -f "$kresna_dir/$raster" && ! -f "$kresna_source/$raster" ]]; then
    printf 'Kresna is missing %s.\n' "$raster" >&2
    fail "Copy verified elevation.tif and fuel.tif from a host with the same release to $kresna_dir, then rerun. See docs/runbook.md."
  fi
done

[[ -x "$cuda/bin/nvcc" ]] || fail "CUDA compiler missing at $cuda/bin/nvcc."
command -v cmake >/dev/null || fail 'CMake is required to build the CUDA engine.'
export PATH="$cuda/bin:$PATH"
export LD_LIBRARY_PATH="$cuda/lib64${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"

printf 'Installing the API package into %s.\n' "$venv"
if [[ ! -x "$python" ]]; then
  if ! python3 -c 'import sys; sys.exit(sys.version_info < (3, 12))'; then
    fail 'Python 3.12 or newer with venv support is required.'
  fi
  python3 -m venv "$venv"
fi
"$python" -m pip install "$repo/api"

printf 'Preparing and verifying both landscapes.\n'
install -d -m 700 "$state_dir" "$state_dir/runs"
mkdir -p "$kresna_dir"
for raster in elevation.tif fuel.tif; do
  if [[ ! -f "$kresna_dir/$raster" ]]; then
    install -m 644 "$kresna_source/$raster" "$kresna_dir/$raster"
  fi
done
export WILDFIRE_LANDSCAPES_DIR="$landscapes"
if [[ ! -d "$landscapes/synthetic-01" ]]; then
  "$python" "$repo/deploy/landscapes.py"
fi
"$python" "$repo/deploy/landscapes.py" --all --verify-only
install -m 644 "$repo/data/synthetic/synthetic-01/manifest.json" "$landscapes/synthetic-01/manifest.json"
install -m 644 "$kresna_source/manifest.json" "$kresna_dir/manifest.json"

printf 'Building the Release engine for sm_75.\n'
generator=()
if [[ ! -f "$build_dir/CMakeCache.txt" ]] && command -v ninja >/dev/null; then
  generator=(-G Ninja)
fi
cmake -S "$repo/sim" -B "$build_dir" "${generator[@]}" -DCMAKE_BUILD_TYPE=Release \
  -DWILDFIRE_ENABLE_CUDA=ON -DCMAKE_CUDA_ARCHITECTURES=75 \
  -DCMAKE_CUDA_COMPILER="$cuda/bin/nvcc" -DWILDFIRE_BUILD_TESTS=OFF
cmake --build "$build_dir" --target wildfire-sim --parallel
"$build_dir/wildfire-sim" --version >/dev/null

install -d "$unit_dir"
install -m 644 "$script_dir/$unit" "$unit_dir/$unit"
systemctl --user daemon-reload
systemctl --user enable "$unit"
if [[ "${1:-}" == --start ]]; then
  systemctl --user start "$unit"
  printf 'Start requested. Check the worker and database with --status.\n'
else
  printf 'Worker enabled at boot. Use --start to start it now.\n'
fi
