# Security Policy

## Supported versions

Only the `main` branch and the most recent tagged release receive security fixes.

## Reporting a vulnerability

Do not open a public issue. Use GitHub's private vulnerability reporting on this
repository (Security tab, then "Report a vulnerability"). Include steps to reproduce,
the affected commit or version, and the expected impact.

You can expect an acknowledgement within 7 days.

## Threat model (summary)

The public surface is the job API:

- **No user accounts.** Nothing user-specific is stored beyond run metadata.
- **Untrusted input:** coordinates, wind values, ensemble counts and grid sizes.
  The API validates every field and enforces hard caps (see `docs/api.md`).
- **No arbitrary code execution.** Users submit parameters only. The worker runs a
  fixed, compiled engine binary with a fixed config, never user-supplied code.
- **Rate limiting** applies to job submission, to requests in general and to the
  length of the queue.
- **Secrets** (database credentials, deployment keys) live in environment variables
  and are never committed.

Anything that lets a request run code, read files outside the data directory, or
exhaust the worker is treated as a high-severity issue.

The full threat table, the limits, the response headers, data protection and the
known gaps are in [docs/security.md](docs/security.md).
