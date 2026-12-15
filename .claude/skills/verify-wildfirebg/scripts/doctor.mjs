// SPDX-License-Identifier: GPL-3.0-or-later
// Read-only check: is the native demo of THIS checkout worth driving?
//
//   node .claude/skills/verify-wildfirebg/scripts/doctor.mjs
//
// Exit 0 when every check passes. It never starts, stops or changes anything.
import { execFileSync } from "node:child_process";
import { existsSync, readFileSync } from "node:fs";
import { join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const repo = resolve(
  fileURLToPath(new URL(".", import.meta.url)),
  "../../../..",
);
const results = [];
const check = (name, ok, detail = "") => {
  results.push(ok);
  console.log(`${ok ? "ok  " : "FAIL"} ${name}${detail ? ` (${detail})` : ""}`);
};
const getJson = async (url) => {
  const response = await fetch(url, { signal: AbortSignal.timeout(5000) });
  return { status: response.status, body: await response.json() };
};

console.log(`checkout: ${repo}`);
const statePath = join(repo, "runs/local-demo/state.json");
if (!existsSync(statePath)) {
  check(
    "runs/local-demo/state.json exists",
    false,
    "not started from this checkout",
  );
}
const state = existsSync(statePath)
  ? JSON.parse(readFileSync(statePath, "utf8"))
  : null;
if (state) await doctor(state);
// exitCode, not exit(): exiting with fetch sockets still open aborts Node on Windows.
process.exitCode = state && results.every(Boolean) ? 0 : 1;

async function doctor(state) {
  check("state file", true, `web ${state.web_url}, api ${state.api_url}`);

  // The launcher's own status: every recorded process alive AND the same process (pid plus
  // creation time), so a reused port or pid from another checkout does not pass.
  const python = join(
    repo,
    process.platform === "win32"
      ? "api/.venv/Scripts/python.exe"
      : "api/.venv/bin/python",
  );
  let status = "";
  let owned = false;
  try {
    status = execFileSync(
      python,
      [join(repo, "scripts/dev/local_stack.py"), "status"],
      { encoding: "utf8", stdio: ["ignore", "pipe", "pipe"] },
    ).trim();
    owned = true;
  } catch (error) {
    status = String(error.stderr ?? error.message).trim();
  }
  check(
    `launcher status: all ${Object.keys(state.processes ?? {}).length} processes ours`,
    owned,
    status,
  );

  try {
    const { status, body } = await getJson(`${state.api_url}/v1/health`);
    check(
      "health",
      status === 200 && body.status === "ok" && body.database === "ok",
      JSON.stringify(body),
    );
    const engine = state.engine_exe;
    const built = execFileSync(engine, ["--version"], {
      encoding: "utf8",
    }).trim();
    check(
      "engine version matches the built binary",
      built.includes(body.engine_version),
      `${body.engine_version} vs "${built}"`,
    );
    const head = execFileSync(
      "git",
      ["-C", repo, "rev-parse", "--short", "HEAD"],
      {
        encoding: "utf8",
      },
    ).trim();
    // Informational: a binary built at an older commit is fine unless sim/ changed since.
    console.log(
      `info engine built at ${JSON.parse(built).engine_commit}, checkout at ${head}`,
    );
  } catch (error) {
    check("health", false, String(error));
  }

  try {
    const { body } = await getJson(`${state.api_url}/v1/landscapes`);
    const ids = (body.items ?? []).map((item) => item.id);
    check(
      "landscape synthetic-01 served",
      ids.includes("synthetic-01"),
      ids.join(", "),
    );
  } catch (error) {
    check("landscapes", false, String(error));
  }

  try {
    const response = await fetch(`${state.web_url}/map`, {
      signal: AbortSignal.timeout(5000),
    });
    const html = await response.text();
    check(
      "web app served",
      response.ok && html.includes('id="root"'),
      `HTTP ${response.status}`,
    );
  } catch (error) {
    check("web app served", false, String(error));
  }
}
