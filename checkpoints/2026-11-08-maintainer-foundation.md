# Checkpoint: 2026-11-08, maintainer (set up with Claude), foundation

- **Agent:** maintainer (repository set up by Claude Code under the maintainer's account)
- **Session length:** one setup session
- **Sprint:** 0
- **Branch(es):** `main` (initial commit, direct, as the foundation before branch protection)
- **PR(s):** none (foundation commit)

## Done this session

- Repository `velislav088/WildfireBG` initialised with: licence (GPL-3.0 text), README,
  CONTRIBUTING, CODE_OF_CONDUCT, SECURITY, CHANGELOG (generated), AGENTS.md, CLAUDE.md.
- Architecture decision records ADR-0001 to ADR-0011.
- Contracts v1: `docs/engine-interface.md` and `docs/api.md`.
- Model specification `docs/model/spread-model.md` and provisional `config/spread_model.yaml`.
- Plan (`docs/plan.md`), architecture (`docs/architecture.md`), data sources and attribution.
- Agent context: `agents/` (shared, claude, codex), task template, four Sprint 0 briefs.
- Repository checks: SPDX headers, Conventional Commit validation, pre-commit config.
- CI workflow (repository checks; module jobs activate once their files exist), release
  workflow with git-cliff, issue and PR templates, CODEOWNERS, Dependabot.

## Decisions made or changed

- ADR-0001 to ADR-0011 accepted (ADR-0011 proposed).
- Correction recorded in ADR-0010: the GTX 1660 is Turing (sm_75), not Pascal (sm_61). Earlier
  planning text was wrong.

## Contracts touched

- `docs/engine-interface.md`: created (v1).
- `docs/api.md`: created (v1).
- `config/spread_model.yaml`: created (schema v1, model 0.1-provisional, uncalibrated).

## Tests and checks

- Repository checks are defined but not yet executed in CI on this repository.
- No code yet, so no module tests exist.

## Blockers and open questions

- Pushing from this session was refused: the Claude GitHub App is not installed for
  `velislav088/WildfireBG`. The maintainer must install it (or reconnect GitHub) before
  agents can push branches or open PRs.
- The GitHub Project "WildfireBG Project" must be linked to the repository, and its status
  columns (Ready, In progress, Blocked, Done) checked.
- Licence text: copied from the local GPL-3.0 file because www.gnu.org is blocked from this
  environment. Verify it against https://www.gnu.org/licenses/gpl-3.0.txt once.
- Reglament: confirm the documentation length and test-account wording in writing.
- ADR-0011 (deployment) needs approval and a VM provider.

## Proposals outside scope

- Enable branch protection on `main` after the first push: require the CI checks to pass and
  block direct pushes, with the maintainer as the only bypass.
- Add a CI check that every Bulgarian locale key exists once `bg` is introduced (Sprint 1).

## Next three actions

1. [maintainer] Install the Claude GitHub App on `velislav088/WildfireBG` (or reconnect GitHub), then tell the session so the first push can happen.
2. [claude] T-001 and T-004: start with ADR-0012 (raster I/O library). Wait for the maintainer's decision before coding the I/O layer.
3. [codex] T-002 and T-003 can start immediately on branches; they do not depend on the engine.

## Notes for the next session

- The foundation is in local git history under the maintainer's account. Git identity is the
  maintainer's GitHub noreply address, with no co-author trailers.
- The repository is not yet pushed. The first push should happen only after the maintainer confirms the
  content, since it becomes public.
- Five foundation commits exist locally on `main`, authored by velislav088 with no trailers.
  `git push` and all GitHub write calls (labels, issues) returned 403 "not accessible" for the
  integration. Reads work through the REST API. Labels and the Sprint 0 issues (T-001 to T-004 and
  ADR-0012) still need creating once write access exists.
- Project board: not linked or populated (no write access).
