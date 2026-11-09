Remaining usage: account quota unavailable; next session pick up WIL-70 T-038.

# Checkpoint: runbook demo accuracy

- WIL-73: Done; skipped as already completed.
- Runbook demo pass: clarified the health URL for custom API ports and that
  synthetic data generation is skipped when a landscape root is configured.
  docs/runbook.md only; demo.ps1 behavior and contracts unchanged.
- PR: runbook branch docs/runbook-demo-check; PR link in session handoff.
- WIL-70: Todo; not started in this limited session. Existing api/tests/conftest.py
  provisions a private PostgreSQL cluster from installed binaries or a supplied
  test URL. Recent API CI passes; confirm runner binaries before planning the test.
  No numbers measured.
- WIL-34 depends on maintainer decision WIL-25; WIL-39, WIL-48, WIL-49 depend
  on maintainer decision WIL-31; WIL-51 awaits the 1 December freeze review.
- Original T-019 checkout contains pre-existing work and remains untouched.
