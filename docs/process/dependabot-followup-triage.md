# Follow-up Dependabot triage, 9 November 2026

This review covers PRs 65 through 72, separately from the first ten-PR scan.

| PR | Update | Decision |
| --- | --- | --- |
| #65 | i18next 24.2.3 to 26.7.2 | Closed: translation major migration deferred. |
| #66 | rasterio floor 1.4 to 1.5.2, still below 2 | Merged after all applicable checks passed. |
| #67 | Playwright 1.64.1 to 1.65.0 | Merged after all applicable checks passed, including browser flows. |
| #68 | pydantic floor 2.10 to 2.14.3, still below 3 | Merged after rebase and fresh green applicable checks. |
| #69 | @eslint/js 9.39.5 to 10.0.1 | Closed: coordinated lint-toolchain major migration deferred. |
| #70 | globals 15.15.0 to 17.14.0 | Closed: lint-globals major migration deferred. |
| #71 | setuptools floor 75 to 84.2.1 | Closed: build-system major migration deferred. |
| #72 | Vite 6.4.5 to 7.3.7 | Closed: bundler major migration deferred. |

## Compatibility and checks

- [Rasterio 1.5.2 release notes](https://github.com/rasterio/rasterio/releases/tag/1.5.2):
  reviewed GDAL wheel updates and raster I/O fixes. The PR changes only the API
  requirement floor, retaining the below-2 cap. Its engine job initially failed
  before tests because the nlohmann/json download returned HTTP 504. One rerun
  passed. No engine or workflow change was needed.
- [Playwright 1.65 release notes](https://github.com/microsoft/playwright/releases/tag/v1.65.0):
  reviewed runner additions and matching browser revisions. Existing CI runs
  under Node and installs the matching Chromium build on each run. The manifest
  and lockfile update together; no UI source or flow changes.
- [Pydantic 2.14.3 release notes](https://github.com/pydantic/pydantic/releases/tag/v2.14.3):
  reviewed schema, validation and serialization fixes. The change retains the
  below-3 cap; API contract tests and the complete applicable CI suite are the gate.

Before each merge, inspect the exact head SHA and latest checks. No failed,
cancelled or pending job is accepted. The existing availability-gated GPU job is
skipped on these PRs; that is not evidence of a GPU test.

The dependency merges use explicit maintainer-authored merge commits, with
Conventional Commit subjects and no co-author trailers. Existing Dependabot
commits remain unchanged.

## Policy

The old exact-major ignores allowed intermediate versions to reopen immediately.
Use semver-major ignores for the deferred packages, including the matching ESLint
package, while continuing to review minor and patch updates. These are version
update deferrals, not upper bounds on dependency resolution or a claim that the
existing unbounded setuptools build requirement is pinned.

Removed custom Dependabot labels that do not exist in the repository. No labels
or repository settings were created. Revisit the migration deferrals after the
tournament; do not remove them automatically during the freeze.

