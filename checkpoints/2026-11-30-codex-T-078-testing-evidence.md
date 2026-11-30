# Checkpoint — 2026-11-30, Codex, T-078 testing evidence

- **Sprint** 2
- **Branch** `docs/T-078-testing-evidence`, at `origin/main` revision `d70ad63`
- **Issue** WIL-117

## Done this session

- Generated [the testing evidence page](../docs/testing.md) from source definitions and cited
  CPU-versus-GPU results from the committed benchmarks and submission checkpoint.
- Added the standard-library generator and its fixtures. **Repository checks** now checks
  the generated page and runs the fixtures.
- Linked the page from the README and the report outline. The work is in the supplied checkout.

## Tests and checks

| Suite | Static definitions | Local runner cases | Difference |
| --- | ---: | ---: | --- |
| API, `api/tests` | 133 | 198 | 65 extra cases from pytest parametrization |
| Deployment | 26 | 26 | Matched |
| Scripts, including launcher and generator tests | 85 | 88 | 3 extra cases from launcher parametrization |
| Vitest | 84 | 125 | 41 extra cases from `it.each` |
| Playwright | 38 | 73 | 35 extra cases from loops over locales, viewports, themes and transitions |
| Axe within Playwright | 7 | 29 | 22 extra cases from locale, viewport and theme loops |

- `pytest --collect-only -q api/tests` and `pytest --collect-only -q deploy scripts` collected
  198 and 114 cases. From `api/`, the CI collection command collected 223 cases, including
  25 launcher cases from 22 definitions already counted under scripts.
- `vitest list --configLoader runner --cache=false --json` listed 125 cases. `playwright test
  --list` listed 73 Chromium cases. Of those, 29 map to the seven definitions that invoke axe
  directly or via helpers. Both runners used installed dependencies from a neighboring checkout
  and the test sources in this checkout.
- `python -m unittest discover -s scripts/docs -p test_testing_evidence.py -v` passed all five
  tests. `ruff check`, `ruff format --check` and `git diff --check` passed.
- The generator's default and `--check` modes passed under Python 3.12 and 3.14. Both versions
  generated identical bytes. The stale-page fixture verified exit 1 and a regeneration hint.
- The static engine inventory found 63 CPU and 13 GPU GoogleTest definitions, of which seven
  compare CPU and CUDA. CMake registers two CPU CLI checks, nine Python test files and four
  CUDA CLI or fixture entries separately. See [CTest registrations](../sim/tests/CMakeLists.txt).

## Blockers and open questions

- T-038 worker failover and takeover is **not yet measured**.
- This checkout has no built engine tests. CTest and GPU results on the page come from committed
  records. Local collection verified the Python and web counts. The hosted CI workflow awaits a run.
- Coverage was omitted. CI has no pinned coverage command, and engine coverage would require an
  instrumented build and test run.
- Linear confirmed WIL-117 was Todo and unblocked. The connector required approval to move it to
  In Progress, and this session could only read the issue.

## Next three actions

1. [maintainer] WIL-117 T-078. Review the local changes and check the Repository checks job on CI.
2. [codex] T-038. Record measured failover and takeover results after the live exercise.
3. [docs lane] Use the generated evidence for the method page, deck and Appendix 1.
