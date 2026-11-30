# Checkpoint: 2026-11-16, claude, planning to the defence

- **Agent:** claude (planning, with the manager role the maintainer delegated on 12 November)
- **Session length:** one long planning session
- **Sprint:** 1, day 4
- **Branch(es):** `docs/planning-2026-11-16-regulations-and-lanes`
- **PR(s):** the pull request that carries this file

## What was found

State was read from `origin/main`, the open pull requests, Linear, the home server and the
Cloudflare account, not from a checkout.

- **Nothing has merged since 12 November** (`main` is at `545e221`). Eleven project pull requests
  are open and green. The review findings on #131, #134 and #136 were fixed on 12 and 14 November
  and not looked at again. #138, #139, #133 and #135 were never reviewed.
- **The Cloudflare account** was created by the maintainer on 16 November. It is empty: no zone
  and no tunnel.
- **The home server** has been up for four days. The GTX 1660 is idle. 175 GB of disk is free.
  Nothing of WildfireBG runs there, and no tunnel connector. `sudo` asks for a password.
- **The laptop CI runner** is offline.
- **The repository is private.**

## What the regulations say

The maintainer supplied the file (`26regl-ns_netit_29102026.pdf`). The full list is in the comment
on M-01 in Linear and in `docs/plan.md`, "Tournament". What changed the plan:

- **Registration by 29 November**, with a shared link that holds the source code, the
  executables, the documentation and the presentation. The earlier plan had the deck and the
  final documents due on 3 December.
- **The defence is 15 minutes including the questions**, not 10 to 15 minutes and then questions.
- **The documentation has a fixed structure and format** (Appendix 1: named sections, Times New
  Roman 12 pt, line spacing 1.5). The Bulgarian report of T-049 has another structure.
- **A paper folder** is handed in at the venue: a flash drive, the documentation, a brochure and
  a signed declaration (Appendix 4). A consent declaration goes to the school before that.
- **The category's text requires test accounts for all main roles.** The project has none.
- **The scoring** gives 35 of 100 points to the implementation, and names version control,
  automated testing, security against popular attacks, user documentation and evidence from
  testing.
- **The category's text names high-performance computing** (parallel and asynchronous
  computation, distributed grid computing) as a variety of distributed applications. That is
  what this project is; the deliverables should say it in those words.

## What the maintainer said

His answers to the planning questions, shortened. His own words are in quotation marks.

- The defence is on 5 December as far as he knows. "We should be absolutely done with everything"
  at about the end of November.
- The name is not final and he wants ideas. He has a free `.app` domain for a year at Namecheap.
- Agents may create the tunnel, the hostname and the DNS records in Cloudflare and report each
  change, and may put the tunnel token on the home server over SSH. A rate rule, an offline
  page and visitor statistics: yes.
- "Agents may use sudo." The server has no backup power and does not update or restart itself;
  someone at home can restart it when he is away. Agents may deploy and restart the WildfireBG
  containers; "they just need to not touch my personal things".
- Both machines will be on in the judging window. The laptop is the presentation machine. Agents
  may start the CI runner and set it to start at logon.
- Codex is available and its usage "should not be an issue". He can run a few Claude sessions
  through the day, has eight hours or more a day, and is available every day.
- The review rule: a fresh independent Claude review after a wait. "You can do it within 12
  hours."
- The two waiting approvals: "You can do what you think is best for F6 on both pull requests,
  and I approve them."
- The repository should be public before the registration and until at least 7 December. GPL-3
  "stays, and that's final".
- Coverage: "if we can scale as much as we can". An Android app "if time allows".
- The interface opens in Bulgarian. Phones matter.
- What bothers him: "the hollowness of the website itself... more features should be added".
  What would embarrass him: "a not impressive enough demonstration and showing a product that
  isn't spectacular or unique in any way". What he refuses to cut: "a good presentation and
  showing complexity and uniqueness".
- He has not read the Bulgarian report and the brochure. He wants a deck in Bulgarian that he
  can edit, and videos of about 3, 5 and 10 minutes with captions.
- There is no set budget; the domain, printing and a VM are "negligible".
- He confirmed that the manager role and the merge rule end on 4 December.

## Decisions made or changed

Made by the maintainer in this session:

- ADR-0023 (approximate minutes, option B) and ADR-0024 (the arrival-time route) are approved.
  Their pull requests set them to Accepted (T-062).
- The 12-hour review rule (`agents/README.md`, "Merging until 4 December").
- Agents act in the Cloudflare account and on the home server as written above.
- The repository is public from 25 November to at least 7 December.

Made by the manager under the delegation of 12 November. Each can be reversed by the maintainer
in one comment:

- **Feature freeze moves from 1 December to 27 November**, and the registration is planned for
  28 November. Reason: the jury may look from the registration on.
- **Six lanes** replace the two paths of 12 November, so that up to six sessions run at once
  without sharing a file. Codex takes three, because its usage is not limited.
- **Scope added** (`docs/plan.md`, "Added on 16 November"), with two gates and a cut order. The
  reason for each item is a line of the scoring or the maintainer's own words.
- **Contract changes until the freeze are accepted by the manager.** This is my reading of "do
  what you think is best for F6": the third part of that question asked whether he keeps
  approving contract changes. If he meant only the two pull requests, he says so and the rule
  goes back.
- **An operator role (T-074, T-075) is proposed**, against his answer of 10 November that the
  project has no accounts. It is in the plan because the regulations ask for test accounts for
  every role, and it is written so that he can cancel it with one word.
- **M-02 is replaced by T-079** (branch protection after the repository is public), **M-06 and
  M-17 are closed**, **M-01 is answered**, **M-20 is done**.

No ADR is written in this session. The ADRs for the cluster API, the settlements route, the
tiles and the accounts are written in their tasks.

## Contracts touched

- `docs/engine-interface.md`: none
- `docs/api.md`: none here. Planned, each with an ADR: T-064 (workers, stats, two run fields),
  T-066 (places of a landscape), T-074 (admin routes), possibly T-069 (landscape listing) and
  T-088 (elevation of a landscape).
- `config/spread_model.yaml`: none here. #138 changes `time_step_s` to 12 as ADR-0023 says.

## Linear changes

- New label group **Lane** with six labels. Every open agent issue has one.
- 27 new agent issues, T-062 to T-089 (WIL-104 to WIL-131), and four maintainer issues, M-23 to
  M-26 (WIL-132 to WIL-135).
- Re-dated: every open issue. Retitled and widened: T-034, T-035, T-038, M-11, M-12, M-14, M-15.
  Promoted from optional: T-034, T-035, T-037, T-038.
- The three sprint milestones have new dates and exit criteria.

## Tests and checks

- No code changed. `git diff --stat` shows documentation only.
- Name ideas were checked against the `.app` registry on 16 November (the list is on M-22).

## Blockers and open questions

- **M-22:** the name and the domain, by 18 November. T-081, T-082, T-084 and the public address
  wait for it.
- **M-24:** one `sudo` command on the home server, by 18 November. T-047 waits for it.
- **The checkbox of Appendix 4** ("Програмният код е мое дело"). The maintainer decides this
  with his mentor (M-25). No agent decides it.
- Not answered yet: the town of the school and the mentor's position (needed by Appendix 1 and
  by the registration).

## Proposals outside scope

- After the tournament: remove the uptime watch (its issue is re-dated to 8 December), and
  decide whether the repository and the site stay public.

## Next three actions

1. [claude, docs lane] T-062: review and merge the backlog, #136 first. Start the laptop runner
   before #138.
2. [codex, api lane] T-064: the cluster API, on a branch from `main` once #136 is merged; the ADR
   can be written before that. [codex, data lane] T-068: the ADR and the tile pipeline, which
   wait for nothing.
3. [codex, deploy lane] T-014: rebase #133 when #136 is merged and run the stack on the homelab.
   [claude, map lane] T-053 when #139 and #134 are merged.

## Notes for the next session

- Linear renders "#136" in a description as a link to the pull request. Check after the first
  merge of T-062 that this did not attach the pull requests to the issue and close it.
- The Cloudflare connector answered the tunnel and zone routes. The Access route answered 403;
  nothing in T-063 needs it.
- The home server's clone at `~/WildfireBG` is at `9876ff7`, behind `main`. T-014 updates it.
- The regulations text is on the maintainer's laptop only. It is not committed.
