#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
set -euo pipefail
deploy=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
if [[ -z ${WILDFIRE_ENGINE_COMMIT:-} ]]; then
    WILDFIRE_ENGINE_COMMIT=$(git -C "$deploy/.." rev-parse --short=7 HEAD)
    export WILDFIRE_ENGINE_COMMIT
fi
base=(docker compose --project-directory "$deploy" -f "$deploy/docker-compose.yml")
# Compose parses .env as data. Never source or eval operator configuration.
"${base[@]}" build config-check >&2
profiles=$("${base[@]}" run --rm -T --no-deps config-check < /dev/null)
compose=("${base[@]}")
if [[ " $profiles " == *" tailnet "* ]]; then
    compose+=(-f "$deploy/docker-compose.tailnet.yml")
fi
if [[ " $profiles " == *" funnel "* ]]; then
    compose+=(-f "$deploy/docker-compose.funnel.yml")
fi
if [[ " $profiles " == *" public "* ]]; then
    compose+=(--profile public)
fi
"${compose[@]}" "$@"
