#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
set -euo pipefail
deploy=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
cd "$deploy/.."
[[ $# == 1 && "$1" == v* && "$1" != *..* && "$1" != *:* ]] || { echo 'Usage: bash deploy/update.sh <v-tag>' >&2; exit 2; }
[[ -z $(git status --porcelain --untracked-files=normal) ]] || { echo 'Refusing update: checkout has local changes' >&2; exit 2; }
git fetch origin main --tags
tag=$(git rev-parse --verify "refs/tags/$1^{commit}")
git merge-base --is-ancestor "$tag" origin/main || { echo 'Tag is not on main' >&2; exit 2; }
for path in deploy/docker-compose.yml deploy/compose.sh deploy/validate.py; do
  git cat-file -e "$tag:$path" 2> /dev/null || { echo "Refusing update: $1 has no $path" >&2; exit 2; }
done
previous=$(git symbolic-ref -q --short HEAD || git rev-parse HEAD)
# Until the services are stopped, a failure puts the checkout back and leaves the site running.
trap 'git checkout --quiet "$previous" || true' ERR
git checkout --detach "$tag"
export WILDFIRE_ENGINE_COMMIT=$(git rev-parse --short=7 HEAD)
bash "$deploy/compose.sh" build
trap - ERR
# Apply migrations with consumers stopped, including the unchanged image case.
# Additive migrations remain when rolling back an image.
bash "$deploy/compose.sh" stop api worker-cpu
bash "$deploy/compose.sh" run --rm migrate
bash "$deploy/compose.sh" up -d --force-recreate
