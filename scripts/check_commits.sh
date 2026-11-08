#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Verify that every commit in a range has a Conventional Commit subject.
# Usage: scripts/check_commits.sh <base-sha> <head-sha>
# Merge commits are skipped. See CONTRIBUTING.md and ADR-0006.

set -euo pipefail

base="${1:?base sha required}"
head="${2:?head sha required}"

pattern='^(feat|fix|perf|refactor|docs|test|build|ci|chore|style|revert)(\([a-z0-9][a-z0-9._-]*\))?!?: [^A-Z].{0,71}[^.]$'
failed=0

while IFS=$'\t' read -r sha subject; do
  if [[ "$subject" =~ $pattern ]]; then
    continue
  fi
  echo "::error::Commit $sha does not follow Conventional Commits: '$subject'"
  failed=1
done < <(git log --no-merges --format='%H%x09%s' "${base}..${head}")

if [[ "$failed" -ne 0 ]]; then
  echo "Expected: <type>(<scope>)!: <lowercase imperative summary>, 72 characters or fewer."
  echo "See CONTRIBUTING.md (Commit messages)."
  exit 1
fi

echo "All commit subjects conform."
