# Definition of done

A task is done when all of the following hold. The agent checks each item, and the
reviewer confirms it.

## Code

- [ ] Acceptance criteria in the task brief are all met, each shown by a test or a recorded check.
- [ ] Code stays inside the task's scope. Out-of-scope changes are listed in the checkpoint as proposals.
- [ ] Tests added for new behaviour. Engine changes include a determinism check.
- [ ] Linters and formatters pass (`ruff`, `clang-format`, ESLint, Prettier as configured).
- [ ] CI is green on the PR. If the `repo-checks` log says an engine input changed, the GPU runner
      is online before the merge (`docs/runbook.md`, "GPU tests in CI").
- [ ] SPDX headers present on new source files.

## Contracts and data

- [ ] If a contract was touched, `docs/engine-interface.md` or `docs/api.md` is updated and an ADR is linked.
- [ ] Contract tests pass.
- [ ] No secrets, no large data, no generated binaries committed.

## Documentation

- [ ] The matching doc is updated (module README, `docs/`).
- [ ] Any new decision has an ADR.
- [ ] User-facing text has i18n keys (web) or error codes (api).

## Process

- [ ] PR uses the template and links the task and any ADR.
- [ ] PR title is a valid Conventional Commit subject.
- [ ] Commits contain no AI attribution or co-author trailers.
- [ ] Checkpoint written in `checkpoints/`.
- [ ] Task brief status updated, and moved to `tasks/done/` after merge.
- [ ] Linear issue set to Done with a comment (PR link, what is next). The PR body names its Linear id.
