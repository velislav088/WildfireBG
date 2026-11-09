# Private-repository readiness audit

Date: 9 November 2026. Repository: `velislav088/WildfireBG`.
Task: WIL-77 / T-044. Read-only settings audit; no visibility, billing, protection,
application installation or purchase was changed.

**NO-GO**

## Session recheck (9 November 2026, 14:24 UTC)

**NO-GO remains.** No visibility, protection, billing or app settings changed.

| Blocker | Fresh evidence | Owner / next action |
| --- | --- | --- |
| Pro or Student entitlement and remaining compute | Authenticated user is velislav088; plan omitted. Billing usage-summary returns 404 and requests user scope. No active benefit, expiry or remaining balance is proved. | Maintainer: confirm Billing/Education entitlement and remaining compute/budget. |
| Main protection on the private plan | Branch API returns protected:false. Private protection requires Pro or higher under the linked GitHub documentation. | Maintainer: confirm eligibility and enforce the intended protection. |
| Homelab access | Local Tailscale service runs, but status reports NoState, no local tailnet IP/current tailnet/peers. Ping fails with NoState; noninteractive SSH cannot resolve homelab. | Maintainer: restore tailnet access and existing SSH target, run the sm75 script, retain its result; verify authenticated future pulls. |
| Linear and agent private access | Linear issue reads/comments and current GitHub CLI access work. User installations API returns 403 requiring a GitHub App user token. Public access does not prove private repository selection. | Integration administrator: verify each installed app's repository selection and code access. |

Ten recent completed CI runs/all returned attempts total **56 rounded hosted-job
minutes**, mean **5.6 minutes/run**. This excludes skipped and self-hosted jobs.
At 20 runs/day this implies 1,568 minutes/14 days or 3,360 minutes/30 days, before
other repositories, storage, retries and shared compute use. This is a workload
estimate, not remaining included allowance. Runs sampled:
42634038923, 42633530397, 42632976912, 42607998174, 42607590290,
42607153648, 42606676594, 42606661247, 42606467376, 42606311146.

The laptop runner is now registered with gpu-sm120. The obsolete enable-variable
gate was removed by PR #106; main pushes must run GPU tests. Its installed pre-job
event guard rejects PR/fork execution before workflow steps. This does not clear
the separate homelab or entitlement blockers. No gpu-sm75 runner/result exists.

Decision and recovery commands were posted on WIL-78, WIL-80 and WIL-75.
The original secret-scan result below is retained; this targeted blocker recheck
does not claim a new full-history scan. Private-plan protection and billing/app
rules were rechecked against the primary GitHub documentation linked below.

## Original audit evidence (earlier snapshot)

The history scan passed. Account entitlement and private access are not yet proven,
and the required homelab check is still open. This is a readiness decision, not a
claim that a secret was found.

## Blockers and owners

| Blocker | Owner | Evidence needed to clear it |
| --- | --- | --- |
| Active Pro entitlement and available private Actions budget are unverified. | Maintainer | Confirm active plan/Student benefit and expiry in account Billing/Education, remaining included compute and a suitable spending/stop budget. The API omitted the plan and could not read billing. |
| Main is currently unprotected. Private branch protection and CODEOWNERS enforcement require a qualifying plan. | Maintainer | Confirm Pro or higher and complete the existing main-protection decision/settings before relying on enforcement. This audit must not change settings. |
| The required GTX 1660 check still depends on an anonymous homelab clone. | Maintainer, with engine owner | Complete WIL-80 / M-19 after its script is merged, before changing visibility; provision and test authenticated access for later pulls. |
| Linear and agent installation access to a private repository could not be enumerated with current credentials. | Maintainer / integration administrator | Confirm the repository is selected in the installed Linear and agent apps, with private repository/code access where required. Record the successful post-change checks below. |

Re-run the affected checks when evidence is supplied and replace this flag explicitly.
Do not infer Pro activation solely from possession of the Student Developer Pack.
The visibility action belongs to WIL-78 / M-17; reopening belongs to WIL-79 / M-18.

## Secrets and personal data

Fetched all configured remotes and tags. At the audit snapshot, main was
`2712a7645a4b691d946f5c5a1dd057a904080952`. There were 183 reachable commit objects
across local and remote refs, including retained unmerged work. Gitleaks 8.30.1,
downloaded from the upstream release and checked against its published SHA-256
manifest, scanned 181 patch-bearing commits, about 2.13 MB: exit 0, zero findings.
The difference in counts reflects merge/empty commits, not a main-only scan.

Reproduction, from a complete clone:

```sh
git fetch --all --tags
git rev-list --all --count
gitleaks git --log-opts="--all --full-history" --redact=100 \
  --ignore-gitleaks-allow --report-format=json \
  --report-path=<outside-repository>/history-redacted.json .
```

The redacted reports and downloaded binary were kept outside the repository.
No secret values, credential-bearing URLs or scanner match excerpts are included
here. No history was rewritten. This covers reachable history, not other people's
clones, unreachable objects or untracked local secrets; zero findings is not a
guarantee that every possible secret format is detectable.

A separate metadata/text pass inspected 529 historical blobs, 522 textual:

- Every reachable author and committer address is a GitHub noreply address.
- No other email address, private-host URL hint, tracked real `.env`, private-key
  filename or credential file was found by the additional searches.
- The only tracked environment files are `.env.example` and `api/.env.example`;
  their local database password is an explicit change-me placeholder.
- Historical checkpoint versions contain local machine paths: 23 blob versions
  match Windows-user paths and 26 match Unix-style user paths; these sets overlap
  because Windows paths also contain `/Users/`. They disclose a machine account
  alias and workstation layout, not a discovered credential. Keep the historical
  reproducibility notes; use `<workspace>` placeholders in new public examples.
- Public metadata intentionally includes the GitHub handle and attribution authors.
  No personal email was found. The maintainer should review whether old machine
  aliases are acceptable before the later public reopening.

Upstream scanner: [gitleaks 8.30.1](https://github.com/gitleaks/gitleaks/releases/tag/v8.30.1).

## Plan, Actions and protection evidence

Authenticated `gh api user` identifies the maintainer account, but returns no plan
field. The user billing-summary endpoint returned 404 with a missing-user-scope
hint. **Active Pro status is unknown**, not confirmed inactive. No authentication
scope was changed.

Current repository API evidence:

- Visibility public; no Pages site; zero public forks recorded.
- Actions enabled, allowed actions unrestricted. Five hosted CI jobs use
  `ubuntu-latest`. The GPU job is conditional; `GPU_RUNNER_ENABLED` is absent
  and no self-hosted runner is registered, so the job is skipped.
- Main branch endpoint reports `protected: false`.
- Existing token has repository read/push/admin permissions, but that does not
  prove every connected app will retain private-repository access.

GitHub currently documents Free/Pro included compute as $12/$18 monthly credits,
shared with eligible compute products. At the documented standard Linux rate
of $0.006/minute, these are equivalent to 2,000/3,000 minutes if nothing else
consumes the credit. Artifact allowances are 500 MB/1 GB; cache is separate.
Account Billing is authoritative for the actual plan, remaining allowance and
any account-specific billing transition.
[Billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions),
[runner pricing](https://docs.github.com/en/billing/reference/actions-runner-pricing).

### Measured CI estimate

Ten recent completed CI runs, including failed runs and all returned retry
attempts, total **74 rounded hosted-job minutes**, mean **7.4 minutes/run**.
Jobs are rounded separately, excluding skipped/self-hosted jobs. Dynamic
Dependabot update-service workflows were excluded. This is a conservative
ordinary-CI workload estimate, not an invoice or a claim about special exemptions.

| Run | Rounded hosted-job minutes |
| --- | ---: |
| 42585658221 | 6 |
| 42585402308 | 6 |
| 42585020717 | 5 |
| 42584769283 | 5 |
| 42584360250 | 5 |
| 42584325342 | 7 |
| 42584319733 | 7 |
| 42584073483, both attempts | 17 |
| 42584063559 | 9 |
| 42584052683 | 7 |

At 20 ordinary CI runs/day: approximately 2,072 minutes for 14 days, or
4,440 minutes for 30 days. At the standard Linux rate that is about $12.43/$26.64
before included credit, storage, other repositories and other products. These
are extrapolations, not measured monthly consumption. Private runner capacity,
the redesign and retries can increase durations. Set a budget and alerts;
do not assume a previously free public workload remains free.

Protected branches are supported for private personal repositories on Pro,
not Free. CODEOWNERS as a file remains, but enforced code-owner review also
depends on the plan and configured rules.
[Protection availability](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches),
[plans](https://docs.github.com/en/get-started/learning-about-github/githubs-plans).

## Integrations and workflows

| Component | Verified now | Private-period action |
| --- | --- | --- |
| Linear | Connected tools work; existing PRs are linked. | Administrator verifies installed app repository selection and private/code permissions, then checks a test PR link after the switch. |
| Agent GitHub app / CLI | CLI can read and push; provider app permissions cannot be independently enumerated. Installation APIs returned 403/401. | Confirm private repository selection for each agent provider; re-authorize only if access fails. Do not assume the public-only connection is sufficient. |
| Dependabot | Updates and config checks are running. | Check the first private update/PR. Tokens/secrets for private registries are unnecessary for the current public package registries. |
| CODEOWNERS | File names the maintainer. | Preserve it; verify qualifying plan and actual review rules. |
| Release | Tag-triggered workflow uses checkout, git-cliff and action-gh-release, with repository-scoped contents-write permission. | Public third-party actions remain downloadable; release workflow should operate within the private repo once Actions is enabled. Verify on the next legitimate tag; this audit creates no release/tag. Private releases/assets require authenticated readers. |

The repository hooks API returned an empty list; GitHub Apps are not proved absent
by that response. Installed applications could not be listed with this token.
No app was installed, disconnected or reconfigured.
[GitHub App access](https://docs.github.com/en/apps/using-github-apps/reviewing-and-modifying-installed-github-apps),
[Linear setup](https://linear.app/docs/github).

After the maintainer changes visibility, verify in this order: authenticated
clone/fetch, a legitimate branch push, green main CI, PR link in Linear, access
from each agent, and a Dependabot update. Restore access through the account
installation settings if necessary. Keep issue identifiers out of PR bodies
when they refer to maintainer-owned or still-open work.

## Links, policy, licence and data

README has no CI badge or hard-coded raw repository URL at this snapshot.
Its relative links remain usable to authorized readers, as do the report's
relative source links. They become inaccessible to anonymous judges/readers
during the private interval. GitHub blob/raw URLs, PRs, CI runs, artifacts and
release downloads in checkpoints or shared links require authentication.
External dataset, DOI and upstream documentation links are independent.

`SECURITY.md` directs reporters to Security / Report a vulnerability. GitHub's
repository advisory/private vulnerability-reporting feature is documented for
public repositories, so this instruction must not be assumed usable during
the private interval. The maintainer should designate an existing private
team channel for security reports and communicate it to authorized reviewers;
no personal contact address is invented here.
[Advisory availability](https://docs.github.com/en/code-security/concepts/vulnerability-reporting-and-management/repository-security-advisories).

`LICENSE` and `docs/data/ATTRIBUTION.md` are unchanged. GPL-3.0-or-later
source notices and the recorded Copernicus, land-cover and Open-Meteo attribution
remain present; no new dataset or redistribution was introduced by this audit.
Visibility is not a licence or data-source change. The attribution file records
the earlier 9 November source-term checks; retain those notices in the app/report.
No legal file was edited.

Current fork count is zero, but making the repository private does not revoke
existing public copies or make any public fork private.
[Visibility effects](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/managing-repository-settings/setting-repository-visibility).

## Clone access and homelab

There are **zero repository deploy keys**. Anonymous cloning will stop working.
No homelab session or private-repository clone test was available in this audit.
Complete the required Turing check while public as specified in the maintainer
decision, then arrange a repository-limited read-only deploy key or a narrowly
scoped token for later authenticated fetches. Store private material only on the
homelab/credential store. Never copy a token into a URL, command transcript or git.

Current laptop CLI access is authenticated, but agent app access is a separate
authorization. The maintainer must verify both. This audit does not generate
keys, buy infrastructure or commit to a VM/domain.

## Make it public again — target 23 November

Owner: maintainer. Target WIL-79 / M-18 date is 23 November; its stated hard limit
is 27 November, before the final judging smoke check.

- [ ] Re-run the full-history redacted secret scan after fetching all refs/tags,
  including commits made during the private period. Review changed personal
  data and environment examples. If a real credential is found, stop, rotate it
  and let the maintainer decide history remediation before any public exposure.
- [ ] Confirm README/report links, licence, SPDX notices and all data attributions.
  Recheck any added data source against its terms.
- [ ] Verify main CI, required checks, CODEOWNERS/protection and current app access.
  Review private artifacts/releases for accidental credentials or personal data.
- [ ] Maintainer changes visibility to public in GitHub settings.
- [ ] From a logged-out browser and anonymous clone, verify README, report/source
  links, badges if added, and release links; verify the public live URL if deployed.
- [ ] Re-run CI to regenerate fresh mobile screenshots/artifacts: the existing
  14-day retention may expire around the reopening date.
- [ ] Verify security-reporting instructions and availability after reopening,
  and reconfirm Linear/agent/Dependabot access.
- [ ] Confirm the competition's public-link submission requirements with the
  maintainer's regulations decision and record the logged-out check in M-18.

Do not change visibility, protection or budgets through an agent as part of this task.
