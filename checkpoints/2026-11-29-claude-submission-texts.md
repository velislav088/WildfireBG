# Checkpoint: 2026-11-29, claude, submission texts and package

- **Agent:** claude
- **Session length:** about 3 hours
- **Sprint:** 2
- **Branch(es):** `docs/submission-texts`
- **PR(s):** this one; #151 (deck builder) merged earlier today under the docs-only rule

## Done this session

- Built the first submission package outside the repository: source zip, the engine as a Windows
  executable with a launcher and the Kresna tile, the built web app, the Bulgarian report as PDF
  and DOCX, the deck, the brochure.
- Verified the engine: Release build with CUDA (sm_75 and sm_120) and a static C++ runtime, so the
  executable depends only on `KERNEL32.dll`. CTest 90 of 90 (4 skipped without `rasterio`), 17 GPU
  tests on the RTX 5050. A 500-fire ensemble on the Kresna tile: 5.1 s on the CPU, 1.9 s on the GPU,
  byte-identical rasters. The zip was run from a clean folder.
- Closed the open `[TODO]` markers of the report, the brochure and the deck. There is no public
  deployment (T-014 is still a draft) and no domain, so the address line is the repository link and
  the text says that the demonstration runs live at the defence. The brochure has a QR code to the
  repository (`docs/brochure/qr-github.svg`, made with `segno`; the package is not a dependency).
- Replaced the test counts, which dated from 9 November, with the results of a run on 29 November:
  90 (CTest: 75 GoogleTest cases, 13 on the GPU, and 15 script tests), 216 (API, pytest), 97 (Vitest),
  58 (Playwright). The English report, the Bulgarian report and `numbers.md` change together.
- Added the stage of 29 November. No feature work was merged between 17 and 29 November.

## Decisions made or changed

- none

## Contracts touched

- `docs/engine-interface.md`: none
- `docs/api.md`: none
- `config/spread_model.yaml`: none

## Tests and checks

- `node scripts/docs/build_pdf.mjs report`: 5 pages, Times New Roman only, 0 open markers.
- `node scripts/docs/build_pdf.mjs brochure`: 2 pages, 0 open markers.
- `python scripts/docs/build_pptx.py`: 14 slides, 0 open markers.

## Blockers and open questions

- The maintainer must read the Bulgarian report PDF and approve the texts (M-10).
- Open and untouched: #154 (time slider, one check failing), #133 (deployment, draft), #135, #143,
  #146, #149, #150, #152, #153. They are not part of the package.
- The QR code should be scanned with a phone before the brochure is printed.

## Proposals outside scope

- none

## Next three actions

1. [maintainer] Read the report PDF, upload the package folder to Drive, share it as view-only, and
   paste the link into the registration.
2. [maintainer] Decide whether #154 and the deployment are worth finishing before 5 December.
3. [claude] Rebuild the package from `main` after any merge, and rerun the clean-folder test.
