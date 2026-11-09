# Checkpoint: 2026-11-09, codex, T-043 cleanup and selected queue

- **Agent:** codex
- **Session length:** one session
- **Sprint:** 1 / 2
- **Branch(es):** `docs/T-044-private-readiness`, `chore/T-043-repo-cleanup`
- **PR(s):** #77 (audit); cleanup PR linked from WIL-76

## Done this session

- WIL-77 T-044 audit merged in #77 only after green checks; main CI
  [42586985984](https://github.com/velislav088/WildfireBG/actions/runs/42586985984)
  passed on a316866. WIL-77 marked Done. Its result remains **NO-GO**.
- Report `docs/process/private-readiness.md` covers every requested check, evidence,
  owners, CI estimate, credential/access gaps and the 23 November reopening checklist.
- Posted the required NO-GO result on WIL-78. No repository visibility, protection,
  billing, app installation, authentication scope or infrastructure purchase changed.
- Full-history gitleaks 8.30.1: zero findings; metadata audit found only GitHub noreply
  emails and historical machine aliases. No secret values committed or posted.
- WIL-76 T-043: removed 24 merged remote heads, 27 merged local heads, six clean
  disposable worktrees and ten genuinely unused labels. Fresh PR/head equality and
  merge-commit reachability checks prove these were already delivered squash merges.
- Full deleted/kept lists are in `docs/process/repository-cleanup.md`. No unmerged
  work was deleted. Normal worktree removal only; no force-push/history rewrite.
- Archived completed T-020 and T-044 briefs after their green main runs.
- Fixed the genuine README ADR-0005 link typo and obsolete status, and documented the
  existing small browser GeoTIFF fixture as an explicit ignore-rule exception.
- No tracked file exceeds 500,000 bytes. Maximum: desktop-outside.png, 369,584 bytes.
  Cache/run/env/build/venv payloads are not tracked; intentional small fixtures/manifests stay.
- No GitHub issues were open. Added Linear migration comments to eight already-closed
  task issues; kept closed architecture/CI issues and labels still used historically/configured.

## Selected queue disposition

- WIL-65 T-033 is already Done. Rechecked #46–#55: five majors closed, five Python
  updates merged; exact major ignore rules remain. No duplicate task or PR.
- WIL-46 T-020 is already Done after #64/main 42585020717; its brief is now archived.
- WIL-40 T-022 is Claude-owned and In Progress, awaiting its maintainer review/format
  decision. Do not take over the report.
- WIL-34 T-018 remains blocked: WIL-25 / M-05 approved only origin; its sole comment
  explicitly leaves bounds undecided. No contract change or web implementation started.
- WIL-39 T-014, WIL-48 and WIL-49 remain blocked by WIL-31 / M-04, which is Todo with
  no decision comments. Credits/domain remain options; nothing bought or provisioned.
- WIL-74 T-041 redesign is Claude-owned/In Progress. At queue review it had no PR
  attachment and was being edited in its own worktree. CI/E2E infrastructure retained;
  no frontend source or flow was edited.
- Optional WIL-70 was identified, but the maintainer explicitly answered to keep to
  the named queue. It was not started. WIL-73 remains Backlog for the separate new scan.

## Decisions made or changed

- Only evidence-backed cleanup. Existing historical screenshots/report figures,
  manifests, checkpoints and used issue labels remain.
- Three merged worktrees retain private/local cached state; one recently active
  engine-owner worktree is retained for handoff. These exceptions are explicit,
  not claims that every merged local workspace was disposable.
- PR bodies contain no maintainer-owned or still-open Linear IDs, per the new
  standing rule. PR links and status updates are sent through Linear comments.

## Contracts touched

- `docs/engine-interface.md`: none
- `docs/api.md`: none
- `config/spread_model.yaml`: none

## Tests and checks

- Temporary repository-relative Markdown file/image-target checker: 124 targets
  across 109 tracked Markdown files before this report/brief addition; passed after
  fixing the README typo. No repository link-check command existed.
- External/authenticated link implications reviewed in T-044; no claim of checking
  every external HTTP URL or heading anchor.
- Ignore probes passed for caches, landscape rasters, runs, env files, virtual
  environments, node_modules and build objects. Explicit test exceptions preserved.
- Normal PR/main CI and final fresh remote/open-PR proof gate the cleanup merge.
  Final run URLs and outcomes are recorded in WIL-76.

## Blockers and open questions

- [maintainer] WIL-78: NO-GO until active plan/budget, private protection, installed
  app access and authenticated homelab continuity are evidenced.
- [maintainer/engine owner] WIL-80: finish the GTX 1660 check before anonymous clone
  access ends. Its T-042 script merged while this audit was in progress.
- Original `feat/T-019-engine-device` retains unmerged commits 2722e58 and 69dc151,
  plus untracked notes. Do not delete or reset that checkout.
- Private/cache worktrees: WildfireBG-ci63, WildfireBG-claude, WildfireBG-web.
  Recent engine handoff: WildfireBG-own. Preserved intentionally.

## Linear updates for the maintainer

- Linear is connected. WIL-77 Done, WIL-78 receives the NO-GO flag; WIL-76 follows
  In Progress → In Review → Done only after its merge and green main.
- Decision owners/statuses were not changed. The corrected M-17 target is WIL-78.

## Next three actions

1. [maintainer] WIL-78 / WIL-80: clear the private-readiness blockers and homelab gate;
   execute WIL-79 reopening checklist on 23 November.
2. [maintainer] WIL-25 / WIL-31: decide bounds and deployment so WIL-34 and WIL-39,
   then WIL-48/WIL-49, can proceed.
3. [claude + codex] WIL-74: finish the redesign; Codex watches its PR's CI/E2E and fixes
   infrastructure flakes while frontend/flow behavior stays with Claude.

## Notes for the next session

- Keep to the named queue; optional WIL-70 remains untouched.
- Cleanup working tree is WildfireBG-t043. Exact removal and retention lists are
  committed in the process report, including all removed branch names.
- Original dirty checkout and all active/open PR worktrees remain available.
