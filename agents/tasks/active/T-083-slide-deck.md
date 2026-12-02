# T-083: Slide deck in Bulgarian (editable)

- **Status:** In review (first draft builder; the deck is regenerated after the freeze)
- **Owner:** agent:claude (docs lane; Codex reviews the build script)
- **Sprint:** 2
- **Linear issue:** WIL-121
- **Branch:** `docs/T-083-slide-deck`

## Goal

The defence lasts 15 minutes including questions: about 9 minutes of talk and demo, 5 of questions. An
editable `.pptx` is part of the shared folder; the first draft is due before 26 November.

## Scope

- `scripts/docs/build_pptx.py`: builds a 16:9 deck, Bulgarian text and speaker notes, from the outline
  and the Bulgarian documentation. Text is editable (no text in pictures). Arial, the colours of
  `web/src/tokens.css`.
- Twelve slides, then two backup slides (limits, real and simplified). Anything not finished is marked
  `[TODO]` on the slide.

## Acceptance criteria

- [ ] The first draft is in the shared folder by 26 November (the maintainer copies it, M-12).
- [ ] The maintainer edits it (M-12).
- [ ] The timing is checked in a mock session (T-086).
- [ ] The `[TODO]` slides are filled after the freeze: the two-machine numbers and failover (T-047), the
      name, the address and the QR code (M-22, T-014), the screenshots.

## How to build

```
pip install -r scripts/docs/requirements.txt
python scripts/docs/build_pptx.py     # dist-docs/presentation.pptx
```
