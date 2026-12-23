# WIL-149 public repository privacy audit

- **Status** In review
- **Branch** `chore/WIL-149-privacy-checks`

## Scope and acceptance criteria

- [x] Inspect the current sources, submission materials, metadata, local handoff folder,
  commit identities and reachable Git history before editing.
- [x] Remove personal references from the public tree. Keep the file and commit inventory
  private and preserve existing commits.
- [x] Test that CI blocks private documents and flags personal data without logging values.
- [x] Document the private submission workflow in `agents/README.md`.

## Verification

Run `python -m unittest discover -s scripts/ci -p test_check_private_data.py` and
`python scripts/ci/check_private_data.py` with private terms supplied locally. Expect the
tests to pass and the tracked tree to have zero findings.
