#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
set -euo pipefail
umask 077
deploy=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
destination=${WILDFIRE_BACKUP_DIR:-"$deploy/backups"}
mkdir -p -- "$destination"
file="$destination/wildfire-$(date -u +%Y%m%dT%H%M%S%N).dump"
temporary=$(mktemp "$destination/.backup-XXXXXXXX")
trap 'rm -f -- "$temporary"' EXIT
# Custom format is compressed by PostgreSQL and checked before retention runs.
bash "$deploy/compose.sh" exec -T postgres pg_dump -U wildfire -d wildfire -Fc --exclude-table-data=public.run_outputs > "$temporary"
bash "$deploy/compose.sh" exec -T postgres pg_restore --list < "$temporary" > /dev/null
mv -- "$temporary" "$file"
mapfile -t backups < <(find "$destination" -maxdepth 1 -type f -name 'wildfire-*.dump' -printf '%f\n' | sort -r)
for ((i=7; i<${#backups[@]}; i++)); do rm -- "$destination/${backups[i]}"; done
printf 'Backup written: %s\n' "$file"
