# Do not touch without approval

These are locked. Changing any of them requires an ADR and the maintainer's approval.
Agents must not edit them as part of a normal task.

## Contracts

- `docs/engine-interface.md`: engine CLI, request schema, exit codes, output files.
- `docs/api.md`: HTTP routes, payloads and error codes.
- The schema of `config/spread_model.yaml` (keys and meanings). Values may change under
  a task that calls for it, with the model version updated.

## Decisions

- Licence (GPL-3.0-or-later, ADR-0002).
- Stack choices (ADR-0003), unless an ADR supersedes them.
- Language policy (ADR-0005) and commit convention (ADR-0006).

## Paths

- `LICENSE`
- `.github/CODEOWNERS`
- `.github/workflows/release.yml` (release process)
- `docs/decisions/` (the body of an existing ADR is never edited; new ones are added. Only the
  Status line may change, to point at the ADR that supersedes or amends it)
- `docs/data/ATTRIBUTION.md` (legal text, changed only with the source's current terms checked)

## Things that must never happen

- Pushing to `main` or force-pushing a shared branch.
- Adding AI or co-author attribution to commits or PR text.
- Committing secrets, raw data, or built binaries.
- Changing a model parameter to make a result look better. Parameter changes are recorded
  with a reason and a model version bump.
