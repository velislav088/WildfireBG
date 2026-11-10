# Checkpoint: 2026-11-10, claude, planning session

- **Agent:** claude (planning in the CTO role, at the maintainer's request)
- **Session length:** one long session
- **Sprint:** 0, moving to 1
- **Branch(es):** `docs/planning-2026-11-10-deployment-and-workflow`, `ci/T-054-gpu-job-engine-inputs`
- **PR(s):** #113 (GPU CI gate, CI green) and the planning pull request that carries this file.
  **Neither is merged.** The maintainer merges them, #113 first.

## Decisions made on the maintainer's behalf: check these first

The maintainer said "do what you think is best". These are the calls he may want to change. Each
is recorded in Linear on its decision issue.

1. **Hosting (M-04).** One VM in an EU region; Hetzner Cloud is recommended, any provider that
   meets the specification is fine. The DigitalOcean credit expired and is not used. The
   maintainer creates and pays for the VM and the domain (M-20). ADR-0018.
2. **GPU workers reach the queue over the maintainer's existing Tailscale tailnet**, and need
   only a PostgreSQL connection. ADR-0018.
3. **Run outputs are stored in PostgreSQL**, not on the worker's disk. This is new work in
   `api/` (T-045, T-046) before deployment. ADR-0019.
4. **Deploys are manual**: one script on the VM, tagged commits only. No registry and no deploy
   job. ADR-0018 section 7.
5. **The animation goes ahead (M-16)**, with date gates on 13, 20 and 27 November. It is
   cancelled as a whole if a gate is missed.
6. **The Kresna comparison goes ahead (M-09).** The perimeter was already prepared (T-011a).
7. **"Gated" duration control** was read as three fixed choices (100, 400, 1000 steps), labelled
   in steps, never in minutes. T-048.
8. **The GPU CI job now runs only when an engine input changes** (T-054, #113). On 9 November
   the maintainer asked for the GPU job to run on `main`; with the laptop unplugged, that left
   every merge with a queued job. Engine changes still run it and still fail `main`.
9. **Recommendation, not decided:** keep the repository public and cancel M-17 and M-18. The
   readiness audit is still NO-GO, deployment starts now, and the competition needs it public.

## Done this session

- Read the state from `origin/main`, the open pull requests and Linear. The local checkout in
  `Projects\WildfireBG` was 62 commits behind and gave a wrong picture earlier in the session
  (for example "no open pull requests": there are ten).
- Wrote ADR-0018, ADR-0019 and ADR-0020. Marked ADR-0011 superseded, and the changed clauses of
  ADR-0005, ADR-0009 and ADR-0010 in their status lines. Added the missing index lines for
  ADR-0016 and ADR-0017.
- Revised `docs/plan.md` (requirements, sprints, execution plan, machines, risks) and rewrote
  `docs/deploy-handoff.md` as the decided design.
- Agents: shared-file rules, fresh worktrees, numbered files, Linear ids in pull requests, lane
  takeovers, "what an issue may be waiting for", merge only on the maintainer's word. Updated
  `AGENTS.md`, `CLAUDE.md`, both roles, both workflows and both session prompts.
- Briefs: T-014, T-018 (web half), T-023, T-024, T-045 to T-054. Moved five finished briefs to
  `done/`.
- T-054: gated the GPU CI job on engine input changes (#113). Lane takeover: CI is Codex's.

## Linear changes made

- **Created:** T-045 (WIL-83), T-046 (WIL-84), T-047 (WIL-85), T-048 (WIL-86), T-049 (WIL-87),
  T-050 (WIL-88), T-051 (WIL-89), T-052 (WIL-90), T-054 (WIL-91), T-053 (WIL-92), M-20 (WIL-93),
  T-055 (WIL-94, triage of the nine open Dependabot pull requests, Codex, low priority).
- **Rewritten to match the ADRs, due dates moved earlier:** T-014 (WIL-39, 17 Nov), T-023
  (WIL-48, 18 Nov), T-024 (WIL-49, 20 Nov).
- **T-018 (WIL-34):** now `web` and `Claude`, state Todo, blocked by T-041. The API half is done.
- **Decisions closed with a comment:** M-04 (WIL-31), M-05 (WIL-25), M-08 (WIL-41), M-09
  (WIL-42), M-16 (WIL-72). **M-03 (WIL-30)** closed: the runner was registered on 9 November.
- **Comments, state unchanged:** M-01 (WIL-23, remaining questions), M-02 (WIL-24), M-17
  (WIL-78, recommendation), M-19 (WIL-80), T-041 (WIL-74), T-022 (WIL-40).
- **Blockers added:** every `web/` issue waits for T-041; T-016 waits for T-014 and T-024;
  T-038 waits for T-046; M-11 waits for T-014. T-014 is blocked by T-045 and T-046 only: M-20 is
  deliberately not a formal blocker, so that the deployment files are written before the VM exists.
- **Priority:** T-011b (WIL-45) is High, due 19 November.
- Project documents "Working agreement" and "Schedule" updated to match. The descriptions of the
  `Claude` and `Codex` labels now state the current lanes. A project status update was posted.

## Decisions made or changed

- ADR-0018: new. Supersedes ADR-0011, amends ADR-0010.
- ADR-0019: new. Amends ADR-0009.
- ADR-0020: new. Amends ADR-0005.
- ADR-0021 is reserved for the arrival-time output (T-051).

## Contracts touched

- `docs/engine-interface.md`: none. T-051 will propose an additive output in its own PR.
- `docs/api.md`: none in this session. ADR-0019 section 6 approves two wording edits, which
  T-045 makes. T-052 will propose one optional route and one optional field.
- `config/spread_model.yaml`: none.

## Tests and checks

- `bash scripts/check_commits.sh origin/main HEAD`: all subjects conform.
- `bash scripts/check_spdx.sh`: headers present in 99 source files.
- #113: all checks green; `repo-checks` printed
  `Engine inputs changed since 37061e0...: false`, and the path pattern was run locally against
  seven file lists.
- Referenced file paths in the changed documents were checked against the tree. The ones that do
  not exist yet are the files the new tasks create, and `web/DESIGN.md`, which arrives with #79.
- No engine, API or web test was run: no source file changed.

## Blockers and open questions

For the maintainer, in order:

1. **PR #79 (T-041, WIL-74):** approve or comment on the redesign. Eight web issues wait on it.
2. **Merge #113, then the planning pull request.** Until then the briefs and ADRs are not on
   `main`, and every merge to `main` queues a GPU job on the offline runner.
3. **M-20 (WIL-93):** the VM, the domain, the tailnet. Head of the critical path, due 13 November.
4. **The laptop:** plug it in and start the runner before an engine change is merged (T-051),
   and for T-024.
5. **M-19 (WIL-80):** homelab on, SSH login restored, the GTX 1660 check run.
6. **M-01 (WIL-23):** the questions only the regulations text can answer: file format and
   submission channel; the brochure's required format; presentation equipment and internet; the
   date from which the site must be reachable; any rule on licences or on tools used.
7. **M-17 and M-18:** private or not. Recommendation above.
8. **Nine open Dependabot pull requests (#83, #85 to #92).** Two have failing checks (#83
   TypeScript 7, #86 jsdom 31). T-055 covers their triage; five of them are major versions.

Not checked in this session: current prices and availability at Hetzner (web sources disagreed;
the range in ADR-0018 is an estimate), and whether the Kresna rasters rebuild byte-identically
on Linux (the plan assumes they may not).

## Proposals outside scope

- Remove the old local worktrees under `Projects\` (17 on 10 November, most for merged branches).
  The oldest checkout still has two unmerged commits of an earlier T-019 attempt and untracked
  files; the maintainer decides what to keep.

## Next three actions

1. [maintainer] [WIL-74 T-041, WIL-91 T-054, WIL-93 M-20] Approve #79, merge #113 and the
   planning pull request, create the VM and the domain.
2. [codex] [WIL-83 T-045] Store run outputs in PostgreSQL. Then WIL-84 T-046. Review T-054 first.
3. [claude] [WIL-89 T-051] Open the ADR-0021 pull request by 13 November. Then WIL-45 T-011b and
   WIL-87 T-049. Web work (WIL-34, WIL-86) starts when #79 is merged.

## Notes for the next session

- Linear answered several requests with a temporary 502 in this session. Three issue creations
  succeeded despite the error. List before retrying a create.
- The auto-merge of #113 was refused by the session's permission rules, which is why both pull
  requests are open. The new rule in `agents/README.md` matches that: an agent merges only when
  the maintainer says so in the session.
- After the two pull requests are merged, check the Linear states of T-054 and of any issue the
  integration attached, and restore them if needed (`agents/shared/linear-workflow.md`).
- Two files written earlier in this session by the context-gathering pass were removed from the
  old checkout: `agents/handoffs/2026-11-10-planning-context.md` and
  `checkpoints/2026-11-10-claude-planning-context.md`. This checkpoint and `docs/plan.md` replace
  them; the first contained errors that came from reading the stale checkout.
