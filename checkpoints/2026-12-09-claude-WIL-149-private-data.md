# Checkpoint: personal data out of the public repository (WIL-149), 9 December 2026

## Done

- A full scan of every blob in the history (all branches, tags and `refs/pull/*`) found no phone
  numbers, e-mail addresses, ЕГН or secrets of the author or the mentor. Names, school, town and
  class were in the current tree and in history.
- The current tree no longer holds them:
  - `docs/report/bg/report.md`, `docs/presentation/deck/copy.bg.json` and
    `docs/presentation/speaker-script.bg.md` use `{{key}}` placeholders;
  - `scripts/docs/private_fields.py` fills them at build time from the untracked
    `docs/report/bg/contacts.local.json` (or `WILDFIRE_DOC_CONTACTS`); `build_deck.py` and
    `build_pptx.py` use it, and the report builders already filled `{{key}}`;
  - `contacts.example.json` lists every key;
  - prose says "the author"; commands say `<user>@homelab`; `scripts/dev/backup_pull.ps1` reads
    `$env:WILDFIRE_HOMELAB_SSH`, else `homelab`. The installed scheduled task passes `-Remote`
    explicitly, so it keeps working.
- `scripts/ci/check_private_data.py` runs in CI: Bulgarian phone numbers, ЕГН with a valid checksum,
  e-mail addresses outside an allowlist, and private terms from the local contacts file or the
  `WILDFIRE_PRIVATE_TERMS` secret. Matches of private terms print as `[redacted]`.
- The rule is in `agents/README.md` ("Rules that apply to every agent").

## Not done (needs the maintainer)

- History is not rewritten. A rewrite would not remove `refs/pull/*` on GitHub without GitHub
  Support, and it needs the maintainer's explicit yes.
- The `WILDFIRE_PRIVATE_TERMS` secret is not set. Without it CI checks only the generic patterns.
- The edit history of the PR #145 comment still shows the old text until the maintainer deletes
  the revision on GitHub.
