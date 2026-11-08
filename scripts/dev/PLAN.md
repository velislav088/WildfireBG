# WIL-21 / T-017 local demo implementation plan

Use PowerShell and shell entry points around one Python runner. PostgreSQL 16
native/portable binaries are prerequisites because Docker Desktop is unavailable.
Runtime data lives only in the ignored runs/local-demo directory, with an owner
marker. Existing databases and unrelated processes are never adopted or stopped.

1. Write tests for missing engine/busy port, dotenv parsing, runtime deletion
   boundaries, PID reuse and child-process cleanup. Observe failures, then implement
   local_stack.py and wrappers. psutil in API's dev extra provides cross-platform
   process identity and tree termination; scripts/dev tests join the existing API CI.
2. Implement private PG init/start/readiness/migration, API/worker/Vite processes,
   logs and a state file. Generate an owned synthetic 512x512 tile by default;
   allow an explicit existing landscape root and built engine through local .env.
3. Document prerequisites, one-command start, health, stop/reset and keep-data.
   Verify from an independent clean checkout on Windows, including actual browser
   overlay and no remaining owned processes/data. Exercise Linux entry-point syntax;
   record limits honestly if Linux execution is unavailable.
4. Independent review, required checks, template REST PR naming WIL-21, In Review,
   green PR CI, REST merge, green main CI, Done and Linear handoff comment.

Review focus: partial startup failure, wrong/PID-reused processes, external data,
ports, paths with spaces, malformed dotenv and database-start failure cleanup.
