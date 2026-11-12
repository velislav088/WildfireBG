# Contributing to WildfireBG

Thanks for working on WildfireBG. This project is developed by a solo maintainer
with AI coding agents, so the rules below exist to keep the history readable for
humans and for agents picking up work later.

## Ground rules

1. **English everywhere in the repository**: code, comments, commits, issues,
   pull requests, documentation and decisions. User-facing UI strings go through
   the i18n layer, so they can be translated (Bulgarian is planned).
2. **Nothing goes straight to `main`.** All changes go through a pull request.
   CI must pass before merge.
3. **Every change is linked to a task** (a Linear issue, id `WIL-n`, and a file under
   `agents/tasks/`) and, if it changes a decision or contract, to an ADR.
4. **No secrets in the repository.** Use environment variables. Only
   `.env.example` is committed.
5. **No large data files.** Scripts fetch data; `docs/data/` records source,
   licence and checksum.
6. **Licence header.** Every source file starts with
   `SPDX-License-Identifier: GPL-3.0-or-later`. CI checks this.

## Branches

Use short-lived branches named `<type>/<task-id>-<short-slug>`:

- `feat/T-001-cpu-reference-engine`
- `fix/T-002-queue-retry`
- `docs/T-010-engine-interface`

## Commit messages (Conventional Commits)

Every commit subject follows:

```
<type>(<scope>)!: <short imperative summary>
```

- **type**: `feat`, `fix`, `perf`, `refactor`, `docs`, `test`, `build`, `ci`,
  `chore`, `style`, `revert`
- **scope** (optional but preferred): `sim`, `api`, `web`, `config`, `docs`,
  `scripts`, `ci`, `agents`
- **`!`**: marks a breaking change. Describe it in the commit body under a
  `BREAKING CHANGE:` footer.
- Subject: lowercase after the colon, imperative mood, 72 characters or fewer,
  no trailing period.

Examples:

```
feat(sim): add seeded ensemble runner
fix(api): reject grids larger than the configured limit
docs(agents): add codex workflow
feat(config)!: rename wind_speed to wind_speed_ms

BREAKING CHANGE: spread_model.yaml keys now use explicit units.
```

Commit messages drive the changelog and release notes. `git-cliff` generates them
from this history (see [ADR-0006](docs/decisions/ADR-0006-conventional-commits-and-release-notes.md)),
so do not hand-edit `CHANGELOG.md`. CI rejects pull requests containing
non-conforming commits.

Do not add `Co-Authored-By` trailers or AI attribution lines to commits or pull
request text.

## Pull requests

1. Open a PR from your branch using the template.
2. Fill in the linked task, the ADR (if any), how you tested it, and whether the
   docs were updated.
3. Keep PRs small: one task, one reviewable change. Split otherwise.
4. CI must be green. The GPU test job runs on the maintainer's self-hosted runner.
5. The maintainer merges, or an agent under the rule in `agents/README.md` ("Merging until
   4 December"). Use squash merge, so the PR title becomes the commit.
   The PR title must be a valid Conventional Commit subject.

## Code review

Whoever writes the code, a different reviewer checks it. For AI-written work,
the second model reviews (see `agents/README.md`). Reviews check:

- correctness against the task's acceptance criteria
- contract compatibility (`docs/engine-interface.md`, `docs/api.md`)
- tests for new behaviour and determinism where the engine is involved
- docs and checkpoint updated

## Definition of done

See [`agents/shared/definition-of-done.md`](agents/shared/definition-of-done.md).

## Local setup

Set up pre-commit hooks once:

```bash
pip install pre-commit
pre-commit install --hook-type pre-commit --hook-type commit-msg
```

Module-specific setup is in `sim/README.md`, `api/README.md` and `web/README.md`.

## Reporting issues

Use the issue forms. Bugs need reproduction steps and the commit hash. Tasks use the
task template. Architecture changes start as an ADR proposal.
