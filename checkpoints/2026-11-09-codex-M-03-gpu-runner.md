# Checkpoint: laptop GPU runner repair

**Privacy: NO-GO pending the independent readiness recheck.**

- Agent: codex. Branch: `ci/M-03-gpu-runner`.
- A: local runner registered and online; CI repair awaiting PR/main checks.
- B: blocked, maintainer: Tailscale reports NoState with no peer list; SSH cannot
  resolve homelab. Attempts and commands posted on WIL-80.
- C: in progress in a separate API branch; delegated decision recorded on WIL-25.
- D: blocked on C merging, owner codex.
- E: in progress, owner codex; no repository settings changed.
- F: existing sm75 instructions retained; runner setup follow-up pending.

## Evidence

At session start, main 9970e1f was green with GPU skipped, no enable variable,
and zero registered runners. Registered the Windows runner with label gpu-sm120,
using the verified upstream runner release, outside git. Started it hidden from
the Visual Studio x64 developer environment. Runner credentials remain outside git.

The enable gate is removed; GPU remains restricted to main pushes. CI installs
Python/numpy, builds Release with Ninja for sm120, and fails if no GPU tests exist.
Local CUDA 13.5/MSVC build succeeded on RTX 5050, driver 621.14. CTest: 15 passed,
1 skipped (Kresna rasters not built). Initial run failed on missing numpy;
explicit fixture dependency setup fixes that cause. No engine changes.

Independent review identified the need for a runner-side event restriction, since
a fork can change a workflow condition. Added a job-start hook installed outside
the checkout/application directory. Its eight event cases accept only this repo's
main pushes; CI runs that regression check. Runner restart loads the local hook.

## Next three actions

1. [codex] WIL-30: verify PR checks, merge, verify GPU executes on main.
2. [codex] WIL-34: finish bounds metadata, ADR and API tests.
3. [codex] WIL-78: post privacy recheck with plan, access and protection evidence.
