# Conventions

## Language

- English for everything in the repository: code, identifiers, comments, commit messages,
  issues, PRs, docs, ADRs, briefs and checkpoints.
- User-facing UI text is never hard-coded. It goes through react-i18next keys (ADR-0005).

## Branches

`<type>/<task-id>-<short-slug>`, lowercase, hyphens. Example: `feat/T-001-cpu-reference-engine`.
Never commit to or push to `main`.

## Commits

Conventional Commits (ADR-0006):

```
<type>(<scope>)!: <lowercase imperative summary, max 72 characters, no trailing period>
```

- Types: `feat fix perf refactor docs test build ci chore style revert`.
- Scopes: `sim api web config docs scripts ci agents`.
- Breaking changes: `!` plus a `BREAKING CHANGE:` footer.
- **No `Co-Authored-By` trailers, no AI attribution, no generated-by lines** in commits or PR
  text. The maintainer's account is the only author and contributor.

## Code

- **Engine (C++17):** no exceptions across the CLI boundary. Errors map to the exit codes in
  `docs/engine-interface.md`. Use `std::` types, no raw owning pointers, RAII everywhere.
  Keep the model in one header shared by CPU and CUDA paths. Formatting: clang-format, Google
  style, 4-space indent (see `.editorconfig`).
- **API (Python 3.12):** type hints on every function, Pydantic models for every request and
  response, `ruff` clean. No business logic in route handlers.
- **Web (TypeScript):** strict mode, no `any` without a comment explaining why, functional
  components, no direct `fetch` calls outside `web/src/api/`.
- **No magic numbers.** Every model parameter comes from `config/spread_model.yaml`.
- **Determinism:** no use of wall-clock time or unseeded randomness in the engine.

## Headers

Every new source file starts with:

```
SPDX-License-Identifier: GPL-3.0-or-later
```

(In a comment syntax appropriate to the language, within the first five lines.)

## Documentation

- A change that alters behaviour updates the matching doc in the same PR.
- Decisions get an ADR. Contracts change only with an ADR and maintainer approval.
- Write for an LLM reader as well as a human: explicit names, explicit units, no unexplained
  references to chat history.

## Data

No large files in git. Raw data is fetched by a script under `scripts/data/`, with checksums
in a manifest. Record the source in `docs/data/sources.md`.

## Secrets

Environment variables only. Document new variables in `.env.example` with a safe placeholder.
