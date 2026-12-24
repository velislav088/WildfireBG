# WIL-199: The site and documents show model 0.4

- **Status:** In review
- **Owner:** agent:claude
- **Depends on:** none (the 0.4 config is on `main`)
- **Linear issue:** WIL-199
- **Related ADRs:** ADR-0029
- **Branch:** `feat/WIL-199-site-shows-0.4`

## Goal

No page or document presents 0.3 as the live model.

## Scope

**In scope**

- The home, learn, method and Kresna pages, `web/public/terrain/`, `web/src/three/`,
  `scripts/docs/`, `docs/presentation/`, `docs/report/bg/`.

**Out of scope**

- The map app's run form and result panel. Porting the slide deck to 0.4.

## Acceptance criteria

- [x] The deck and the Kresna page's v1 bake are labelled as model 0.3.
- [x] The home page demo is a new 0.4 bake: grass, row 148, column 346, 6 m/s toward 225 degrees,
  3 hours, 1,800 steps. The maintainer moved it from row 110, column 305, which gave 18 ha.
- [x] Its median burnt area is 20 to 2,000 ha, and the area burnt in any member is larger. If not,
  stop and report; do not move the ignition.
- [x] The maintainer has approved the Bulgarian from a before/after table. No merge before that.
- [ ] The real-app check passes on the merged commit.

## Notes for the agent

- Task 1 of the approved plan is a local commit that is not on GitHub yet. Rebase and push it first.
- A 2-hour run needs a live GPU worker. On a CPU-only stack, check with `--hours 1`, and correct
  the example in `.claude/skills/verify-wildfirebg/SKILL.md`.

## Done when

`agents/shared/definition-of-done.md` holds and Codex has reviewed the PR.
