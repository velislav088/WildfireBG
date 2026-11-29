# Checkpoint: 2026-11-29, claude, public-readiness scan and homelab details

- **Agent:** claude
- **Session length:** about 1 hour
- **Sprint:** 2
- **Branch(es):** `docs/public-readiness-homelab-details`
- **PR(s):** this one

## Done this session

- Scanned the whole repository before it becomes public (M-18): all 438 commits on every
  branch, the pull-request refs and the tag (every added line), plus the text of 144 pull
  requests and 10 issues with their comments. Patterns: tokens and keys, JWT and tunnel
  tokens, passwords in URLs, private and public IP addresses, tailnet names, e-mail addresses,
  Bulgarian phone numbers, home paths, SSH user and host, domain names, risky file names and
  files over 1.5 MB.
- Found no secret. The only passwords are placeholders (`change-me`). No phone numbers or real
  e-mail addresses. No large files. `contacts.local.json` is ignored and was never committed.
- Removed what the repository said about the maintainer's other services on the homelab: the
  list of their container names, the firewall state, the free memory and disk figures, and the
  statement about which ports they publish. The design reasoning stays: the
  WildfireBG stack publishes no host port, so nothing can collide.

## Decisions made or changed

- none. ADR-0022 is edited for its facts only; the decision and its consequences are unchanged.

## Contracts touched

- `docs/engine-interface.md`: none
- `docs/api.md`: none
- `config/spread_model.yaml`: none

## Tests and checks

- A search of the tree for the container names, the firewall name, the disk figure and the
  phrase about publishing on every network interface finds nothing in the files changed here.
- History still holds the old text. Rewriting history was rejected: it would break the commit
  hashes quoted in the documents, and GitHub keeps the pull-request refs.

## Blockers and open questions

- Left as they are, on purpose: `C:\Users\...` and `/home/...` paths in 27 checkpoint files, the
  SSH login `velislav@homelab` in agent briefs, and the candidate domain `wildfirebg.app` in five
  documents (never registered).
- The report names the mentor with his full name and position. The maintainer should confirm he
  agrees before the repository is public.
- When the repository is public: Settings, Actions, "Require approval for all outside
  collaborators". The GPU job already runs only on pushes to `main`.

## Proposals outside scope

- none

## Next three actions

1. [maintainer] Make the repository public after this PR is merged.
2. [maintainer] Turn on approval for all outside collaborators in the Actions settings.
3. [claude] Build the submission package: executables, report PDF, deck, brochure (T-084).
