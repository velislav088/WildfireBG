# Checkpoint: 2026-11-09, codex, T-033 Dependabot triage

- **Agent:** codex
- **Session length:** one session
- **Sprint:** 1 / 2
- **Branch(es):** `chore/T-033-dependabot-triage`
- **PR(s):** T-033 PR pending

## Done this session

- Checked the Linear project for Codex issues before starting. User selected WIL-37,
  WIL-65, WIL-47 and WIL-46; explicitly excluded WIL-34, WIL-39, WIL-53 and WIL-51.
- Merged #59 only after confirming all enabled checks succeeded, no failed/cancelled
  checks and matching head 988018e. Main CI 42582259613 passed on dec1393 including
  Playwright. WIL-37 marked Done and its brief archived in this PR.
- Closed #48 (Vite 8), #52 (React / React types 19), #53 (jest-dom 7),
  #54 (react-i18next 17), #55 (plugin-react 6), each with a deferral comment.
- Added explicit major ignores for these packages and React DOM/type peers. No
  dependency version was edited in this branch.
- Refreshed Python dependency PRs to run the current workflow including Playwright.
  Every Python PR has a release-note review comment; merges require no pending,
  failed or cancelled checks, with only the configured GPU job skipped.

## Dependency review

All five Python PRs raise a lower bound within an already permitted range; the target
versions were already permitted by the previous unconstrained CI installs.

| PR | Package | Release-note assessment |
| --- | --- | --- |
| #46 | psutil 7.2.2 | Platform/process-wait fixes; repository does not import removed bundled psutil.tests. |
| #47 | httpx 0.28.1 | SSL/client certificate fix; ASGI TestClient use is unaffected. |
| #49 | pytest 9.2.0 | Existing range already allows 9.x; repository uses valid config paths, keyword parametrize options and public function fixtures. |
| #50 | uvicorn 0.54.0 | Experimental HTTP/2 trailers/early hints remain opt-in; current HTTP/1 launch does not enable them. |
| #51 | PyYAML 6.0.3 | Python 3.14/free-threading packaging support; Python 3.12 safe_load behavior unchanged. |

Notes reviewed in the Dependabot PR bodies, sourced from upstream:
[psutil](https://github.com/giampaolo/psutil/blob/master/docs/changelog.rst),
[httpx](https://github.com/encode/httpx/releases/tag/0.28.1),
[pytest](https://github.com/pytest-dev/pytest/releases/tag/9.2.0),
[uvicorn](https://github.com/Kludex/uvicorn/releases/tag/0.54.0),
[PyYAML](https://github.com/yaml/pyyaml/releases/tag/6.0.3).

## Decisions made or changed

- No ADR or stack change. Defer frontend major migrations until after freeze.

## Contracts touched

- `docs/engine-interface.md`: none
- `docs/api.md`: none
- `config/spread_model.yaml`: none

## Tests and checks

- Dependabot YAML parsed with PyYAML; eight explicit npm major ignores verified.
- `git diff --check`: passed.
- Individual dependency CI and final main evidence will be recorded before completion.

## Blockers and open questions

- None requiring user input. Same-line dependency PR conflicts are being refreshed.
- WIL-46 proceeds with existing default caps under the user's explicit authorization;
  M-04 may change those numbers later.

## Proposals outside scope

- Existing Dependabot labels are absent from GitHub; left unchanged in this triage.

## Next three actions

1. [codex] WIL-65 T-033: finish gated dependency merges, merge the ignore-rule PR and check main.
2. [codex] WIL-47 T-021: complete axe, keyboard and mobile checks on its separate branch.
3. [codex] WIL-46 T-020: finish public limits using defaults; note pending M-04.

## Notes for the next session

- Worktrees isolate T-033, T-021 and T-020. Existing Claude worktrees stay untouched.
- Maintainer identity confirmed: Git author velislav088 and authenticated GitHub velislav088.
