# Checkpoint: 2026-11-12, claude, planning (third session of the day)

- **Agent:** claude (planning, with the manager role the maintainer delegated on 12 November)
- **Session length:** short; a correction of the second planning session
- **Sprint:** 1 begins
- **Branch(es):** `docs/planning-2026-11-12-spread-over-time`
- **PR(s):** the pull request that carries this file. Merged earlier today: #125, #126, #128, #129.
  Open: #127 (T-045), waiting for Codex.

## What the maintainer said

He answered the three questions of the second session:

1. **Timestamp.** He did not mean the time a run was computed. He meant "seeing how the fire
   grows, meaning from moment one, let's say 10 minutes in, it would be at size X, and then at
   twenty minutes it would be bigger", and whether after a long time it calms down or grows,
   depending on the wind and the other factors.
2. **Cloudflare.** A free account is acceptable. But the domain is not registered, **and he has
   not confirmed that the project is called WildfireBG**. He will not register a domain early.
3. **The home server** stays on. He starts the sessions once this is in the repository.

The question about `sudo` on the home server was not answered.

## What the second session got wrong

- It read "timestamp" as a date and time, promoted T-037 from optional to required for it, and
  put T-053 last in the web chain. Both are reversed here.
- It recorded `wildfirebg.app` as decided, in ADR-0022, in the plan and on M-20. He had said
  "probably". ADR-0022's body is not rewritten (the rule for accepted ADRs); its status line and
  the index now say that the domain is open.

## Done this session

- **T-053 rewritten** as "watch the fire grow": the slider and the animation as before, plus the
  burned area at each moment, the area added in the last interval, and a growth chart. One
  function formats a moment, so the unit can change in one place. It moves ahead of the command
  menu: T-057, T-058, T-053, T-059. Due 24 November, hard gate 27 November.
- **T-052 moved** from 22 to 18 November, because T-053 waits for it.
- **T-060 (new):** an ADR that decides whether moments may be shown in approximate minutes, on
  what evidence, with which words. The maintainer approves it on the pull request.
- **T-037** is optional again, after T-059.
- **M-20 split.** M-20 is now the Cloudflare account and the tunnel, which need no domain.
  **M-22 (new, Decision):** the project's name, then the domain. Latest useful date 19 November.
- **Deployment in two steps** (T-014 brief): on the homelab and reachable over the tailnet first;
  public when the domain and the tunnel token are set. No file changes between them.
- `docs/plan.md`, `agents/README.md`, both prompts, the "waiting for" table and the briefs of
  T-014, T-037, T-052, T-057, T-058 and T-059 follow. The web briefs now say that the product
  name lives in one place.
- Linear: the same changes on the issues, with a correction comment on M-07, M-20 and T-037.

## Decisions made or changed

1. **Watching the fire grow is not cut early.** It was second in the cut order. It is now in the
   "never cut" list, and a missed gate on 27 November is decided with the maintainer instead of
   cancelling it automatically. Reason: he named it as what he wants to see.
2. **Minutes are not promised.** The model's documents say that a step has no calibrated
   duration. The only measurement is one published grass model, where a step matches about 10 to
   14 seconds in moderate wind; forest is unverified, and the Kresna tile is mostly forest. So
   the app shows steps until an ADR says otherwise (T-060). The recommendation going into T-060
   is to show approximate minutes with "≈" and one sentence on where the scale comes from.
3. **"Calms down" is shown as growth that slows.** The burned area cannot shrink in this model.
   The area added per interval can fall to zero, and the chart flattens. A "currently burning"
   layer is not built: the browser has no fuel raster.
4. **Agents do not create the Cloudflare account.** It needs his e-mail, his password and a
   confirmation e-mail, and ADR-0018 says agents never create accounts.
5. **If the name changes, only what a visitor sees changes:** the name in the app, the domain,
   the report, the brochure, the presentation. Repository and code identifiers stay.

## Contracts touched

- `docs/engine-interface.md`: none
- `docs/api.md`: none
- `config/spread_model.yaml`: none
- ADR-0022: status line only.

## Tests and checks

- `bash scripts/check_commits.sh origin/main HEAD`, `bash scripts/check_spdx.sh`,
  `git diff --check`: clean. Documentation only.

## Blockers and open questions

- **M-22** (the name and the domain) decides when the site is public. Nothing is built on it.
- **For the maintainer:** `sudo` on the home server, yes or no.
- #127 (T-045) waits for Codex's review.

## Next three actions

1. [claude, API path] [WIL-84 T-046] Queue rules, then T-060 (the ADR), then T-052 by 18 November.
2. [claude, web path] [WIL-97 T-057] Design system; start with the `frontend-design` skill.
3. [codex] Review #127, then [WIL-39 T-014] the deployment files, tailnet first.

## Notes for the next session

- Do not write a domain name into the repository until M-22 is done.
- The worktree `WildfireBG-sprint-1112` still holds a CUDA build of `main`; remove it after this
  pull request is merged.
