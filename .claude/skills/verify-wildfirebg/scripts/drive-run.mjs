// SPDX-License-Identifier: GPL-3.0-or-later
// Drives one simulation on the running native demo the way a user does, and records evidence.
//
//   node .claude/skills/verify-wildfirebg/scripts/drive-run.mjs [--locale en|bg]
//        [--speed 6] [--toward 90] [--hours 1] [--out runs/verify-evidence/<stamp>]
//
// Reads the web and API URLs from runs/local-demo/state.json (written by demo.ps1 start).
// Exit 0 only when the browser shows the result AND the API and the outputs folder agree.
import { createRequire } from "node:module";
import {
  existsSync,
  mkdirSync,
  readdirSync,
  readFileSync,
  statSync,
  writeFileSync,
} from "node:fs";
import { join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { parseArgs } from "node:util";

const repo = resolve(
  fileURLToPath(new URL(".", import.meta.url)),
  "../../../..",
);
// Playwright is a dependency of web/, not of the repository root.
const { chromium } = createRequire(join(repo, "web/package.json"))(
  "@playwright/test",
);

const { values: args } = parseArgs({
  options: {
    locale: { type: "string", default: "en" },
    speed: { type: "string", default: "6" },
    toward: { type: "string", default: "90" },
    hours: { type: "string", default: "1" },
    out: { type: "string" },
    headed: { type: "boolean", default: false },
  },
});

const state = JSON.parse(
  readFileSync(join(repo, "runs/local-demo/state.json"), "utf8"),
);
const { web_url: web, api_url: api } = state;
const locale = JSON.parse(
  readFileSync(
    join(repo, `web/src/i18n/locales/${args.locale}/common.json`),
    "utf8",
  ),
);
const stamp = new Date().toISOString().replace(/[:.]/g, "-");
const out = resolve(
  repo,
  args.out ?? `runs/verify-evidence/${stamp}-run-${args.locale}`,
);
mkdirSync(out, { recursive: true });

const summary = { web, api, locale: args.locale, out, steps: [], requests: [] };
const step = (name, detail = {}) => {
  summary.steps.push({ name, at: new Date().toISOString(), ...detail });
  console.log(
    `- ${name}`,
    Object.keys(detail).length ? JSON.stringify(detail) : "",
  );
};
const fail = (message) => {
  throw new Error(message);
};

const browser = await chromium.launch({ headless: !args.headed });
const page = await browser.newPage({
  locale: args.locale,
  viewport: { width: 1280, height: 800 },
});
page.on("response", (r) => {
  if (r.url().startsWith(api)) {
    summary.requests.push({
      method: r.request().method(),
      url: r.url(),
      status: r.status(),
    });
  }
});
const consoleErrors = [];
page.on("console", (m) => m.type() === "error" && consoleErrors.push(m.text()));

try {
  await page.goto(`${web}/map`);
  const landscape = page.getByLabel(locale.controls.landscape);
  await landscape.waitFor();
  await page.waitForFunction(
    (el) => el && el.value === "synthetic-01",
    await landscape.elementHandle(),
    { timeout: 15_000 },
  );
  step("map loaded", { landscape: "synthetic-01" });
  await page.screenshot({ path: join(out, "01-map.png") });

  await page.getByLabel(locale.controls.speed).fill(args.speed);
  await page.getByLabel(locale.controls.direction).fill(args.toward);
  await page
    .getByLabel(locale.controls.hours, { exact: true })
    .fill(args.hours);

  // The synthetic tile has cells that cannot burn. Try the centre, then points around it,
  // and keep the first one the API accepts. A refusal is the app's own translated alert.
  const map = page.getByRole("application", { name: locale.map.label });
  const box = await map.boundingBox();
  const offsets = [
    [0, 0],
    [60, 0],
    [-60, 0],
    [0, 60],
    [0, -60],
    [90, 90],
    [-90, -90],
  ];
  const ignitionPrefix = locale.controls.coordinates.split("{{")[0];
  let run;
  for (const [dx, dy] of offsets) {
    await map.click({
      position: { x: box.width / 2 + dx, y: box.height / 2 + dy },
    });
    const ignition = await page
      .getByText(ignitionPrefix, { exact: false })
      .first()
      .textContent();
    const posted = page.waitForResponse(
      (r) => r.url() === `${api}/v1/runs` && r.request().method() === "POST",
    );
    await page.getByRole("button", { name: locale.controls.run }).click();
    const response = await posted;
    const body = await response.json();
    step("submitted", {
      ignition: ignition?.trim(),
      status: response.status(),
      code: body.code,
    });
    if (response.ok()) {
      run = body;
      break;
    }
    await page.getByRole("alert").waitFor();
  }
  if (!run) fail("no ignition point was accepted; see summary.json steps");
  await page.screenshot({ path: join(out, "02-submitted.png") });

  await page
    .getByText(locale.status.succeeded, { exact: true })
    .waitFor({ timeout: 180_000 });
  await page.locator(".probability-image").waitFor();
  await page.getByRole("img", { name: locale.overlay.legend }).waitFor();
  // The status line shows the id without its "run_" prefix.
  const shownId = run.id.replace(/^run_/, "");
  await page
    .getByText(locale.status.runId.replace("{{id}}", shownId), { exact: true })
    .waitFor();
  step("result shown", { run: run.id });
  await page.screenshot({ path: join(out, "03-result.png") });

  // Side effects: the API's record and the files the worker wrote.
  const record = await (await fetch(`${api}/v1/runs/${run.id}`)).json();
  writeFileSync(join(out, "run.json"), JSON.stringify(record, null, 2));
  if (record.state !== "succeeded") fail(`API reports state ${record.state}`);
  // Outputs live in PostgreSQL (ADR-0019); the run folder keeps only the engine log and request.
  const tif = await fetch(`${api}/v1/runs/${run.id}/burn_probability.tif`);
  const bytes = Buffer.from(await tif.arrayBuffer());
  writeFileSync(join(out, "burn_probability.tif"), bytes);
  const magic = bytes.subarray(0, 4).toString("hex");
  if (!tif.ok || !["49492a00", "4d4d002a"].includes(magic)) {
    fail(`burn_probability.tif: HTTP ${tif.status}, first bytes ${magic}`);
  }
  const runDir = join(repo, "runs/local-demo/outputs", run.id);
  const files = existsSync(runDir)
    ? readdirSync(runDir).map((name) => ({
        name,
        bytes: statSync(join(runDir, name)).size,
      }))
    : [];
  writeFileSync(
    join(out, "outputs.json"),
    JSON.stringify({ runDir, files, tifBytes: bytes.length }, null, 2),
  );
  step("side effects checked", {
    state: record.state,
    tifBytes: bytes.length,
    runFiles: files.length,
  });

  summary.ok = true;
  summary.run = run.id;
  summary.consoleErrors = consoleErrors;
  writeFileSync(join(out, "summary.json"), JSON.stringify(summary, null, 2));
  console.log(`PASS: run ${run.id}\nEvidence: ${out}`);
} catch (error) {
  await page.screenshot({ path: join(out, "failure.png") }).catch(() => {});
  summary.ok = false;
  summary.error = error instanceof Error ? error.message : String(error);
  summary.consoleErrors = consoleErrors;
  writeFileSync(join(out, "summary.json"), JSON.stringify(summary, null, 2));
  console.error(`FAIL: ${summary.error}\nEvidence: ${out}`);
  process.exitCode = 1;
} finally {
  await browser.close();
}
