# ADR-0002: License: GNU GPL v3 or later

- **Status:** Accepted
- **Date:** 2026-11-08

## Context

The maintainer asked for a free, public licence in the GPL family. The project is
meant to be open and reusable, and any derivative should stay open.

## Decision

- The code is licensed under the **GNU General Public License v3.0**. The `LICENSE`
  file holds the standard GPL-3.0 text.
- Source file headers use `SPDX-License-Identifier: GPL-3.0-or-later`, the standard
  wording for the GPL-3.0 family. The licence file is GPL-3.0.
- Data is not relicensed. Copernicus and Open-Meteo data keep their own terms, recorded
  in `docs/data/ATTRIBUTION.md`.
- Documentation falls under the same licence unless a later ADR says otherwise.
- CI enforces the SPDX headers (`scripts/check_spdx.sh`).

## Consequences

- Dependencies must be GPL-3.0-compatible (MIT, BSD, Apache-2.0, LGPL, GPL-3.0). Any
  copied code with an incompatible licence is rewritten, not copied.
- Judges and users can read, modify and redistribute the code, with obligations to
  keep derivatives open.

## Alternatives considered

- **MIT or Apache-2.0.** Permissive; rejected because the maintainer asked for GPL.
- **AGPL-3.0.** Would protect hosted derivatives too. Not chosen, but worth revisiting
  if the hosted service attracts forks. Recorded here so the choice is conscious.
