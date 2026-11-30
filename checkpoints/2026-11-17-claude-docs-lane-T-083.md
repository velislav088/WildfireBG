# Checkpoint: 2026-11-17, claude, docs lane: T-072 merged, three Codex reviews, T-083 draft

- **Agent:** claude (docs, map and pages lanes, with the manager role)
- **Session length:** one session (fourth part of 17 November; it follows `2026-11-17-claude-docs-lane-T-072.md`, which says #148 was open)
- **Sprint:** 2
- **Branch(es):** `docs/T-083-slide-deck`
- **PR(s):** #148 (merged), #151 (open, carries this file)

## Done this session

- **Merged #148 (T-072)** as `f836199`: Codex's P2 wording finding fixed (Part 3 no longer implies a bound), the missing brief restored, and the **GPU run** done once the RTX 5050 was visible again (gpu lock taken and released): 1,512 runs, 241 s of engine time on the GPU against 2,172 s on the CPU, identical settings, scores and areas. Codex rereview at `0276c11`, all checks green, runner online; the GPU job passed on the merge commit (run 44047997093). WIL-109 Done.
- **Reviews served for Codex** (all COMMENT, no blocking findings, I read the code but did not run the tests): #143 at `4c08c02` (T-064 implementation of the accepted ADR-0025; three minor notes; the two-machine evidence is still open and the PR stays draft), #135 at `2330408` (T-023; suggest a `/map` check), #133 at `72c8740` (T-014; pin `cloudflared`, add `WILDFIRE_WORKER_PUBLIC_NAME` after #143). The T-062 review criterion is met; WIL-104 stays In Progress for the dependabot decision (T-055).
- **T-083 (WIL-121), PR #151:** `scripts/docs/build_pptx.py` builds the Bulgarian deck (12 slides, 2 backup, notes on every slide). Exported with PowerPoint and inspected.

## Decisions made or changed

- None.

## Contracts touched

- None.

## Tests and checks

- #148: 7 unit tests, CPU and GPU search runs, hosted CI green on the final head and on the merge commit.
- #151: the script builds; no shape leaves the slide; PowerPoint export inspected for slides 2, 3, 5, 6, 7, 8. Google Slides not checked. Hosted CI pending.

## Blockers and open questions

- **#151 needs Codex's review** (or the 12-hour rule after about 20:40 UTC). Numbers on the slides must match the report.
- **Evidence still missing for WIL-97 and WIL-98** (In Progress): a run on the real local stack, Safari, a phone, Lighthouse on the home page.
- **M-22, M-23** (name, domain, nameservers) block T-063 steps 2 and 3, T-080, and the name, address and QR code in the deck, brochure and documentation. **M-10** (approval of the Bulgarian text) is open.
- The Bulgarian documentation does not yet carry the fitted-reconstruction numbers (0.23, GPU 241 s); that is a small T-081 follow-up and needs M-10.
- Two-machine and failover numbers for the deck wait for T-047 and the tailnet (M-19).

## Proposals outside scope

- Remove the old review worktrees (`wf-review-*`, `WildfireBG-t057`, `WildfireBG-t058`, `WildfireBG-c1117` after the checkpoint merges).
- Move the briefs T-057, T-058 and T-072 to `tasks/done/` when their issues close.

## Next three actions

1. [claude] Serve Codex's review of #151; merge on green checks with the other agent's review.
2. [claude, docs lane] WIL-120 T-082 (brochure), then T-022/T-026 loose ends and the Bulgarian fit numbers (T-081 follow-up).
3. [claude, map lane] WIL-92 T-053 (arrival-time animation, #139 and T-090 are merged), then the real-stack run that closes WIL-97 and WIL-98; T-073 uses `docs/data/kresna-2017-observed-scar.geojson`.

## Notes for the next session

- Linear after #148: WIL-109 went to Done (right). After #131 and #134 I reopened WIL-97 and WIL-98 (see above).
- Build the deck with `wf-docs-venv` (python-pptx, PyMuPDF); render it with PowerPoint COM into a fresh folder (`Remove-Item` on the preview folder is blocked).
- CUDA build for the laptop: `sim/build-cuda` through `vcvars64.bat` from `C:\Program Files\Microsoft Visual Studio\18\Community`, arch 120, Python from `wf-docs-venv`.
