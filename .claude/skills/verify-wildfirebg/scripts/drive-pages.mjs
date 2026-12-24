// SPDX-License-Identifier: GPL-3.0-or-later
// Reads the home page and the reading pages on the running native demo at 360 x 780, and records
// evidence that they present the live model: the home replay, the worked example, and the label on
// the pages that keep results of model 0.3.
//
//   node .claude/skills/verify-wildfirebg/scripts/drive-pages.mjs [--locale en|bg] [--out <dir>]
//
// The home replay is played to its end, so a run takes about 30 s. Exit 0 only if every check holds.
import { createRequire } from "node:module";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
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
    out: { type: "string" },
    headed: { type: "boolean", default: false },
  },
});

const json = (path) => JSON.parse(readFileSync(join(repo, path), "utf8"));
const { web_url: web } = json("runs/local-demo/state.json");
const texts = (name) =>
  json(`web/src/i18n/locales/${args.locale}/${name}.json`);
const home = texts("home").home;
const time = texts("time").time;
const methodText = texts("method").method;
const demo = json("web/public/terrain/kresna-demo/meta.json").demo;
const number = (value) => new Intl.NumberFormat(args.locale).format(value);
const stamp = new Date().toISOString().replace(/[:.]/g, "-");
const out = resolve(
  repo,
  args.out ?? `runs/verify-evidence/${stamp}-pages-${args.locale}`,
);
mkdirSync(out, { recursive: true });

const summary = { web, locale: args.locale, out, checks: [], errors: [] };
const check = (name, ok, detail) => {
  summary.checks.push({ name, ok, detail });
  console.log(`${ok ? "ok  " : "FAIL"} ${name}`, detail ?? "");
};

const browser = await chromium.launch({ headless: !args.headed });
try {
  const page = await browser.newPage({
    locale: args.locale,
    viewport: { width: 360, height: 780 },
  });
  const requested = [];
  page.on("request", (r) => requested.push(r.url()));
  page.on(
    "console",
    (m) => m.type() === "error" && summary.errors.push(m.text()),
  );
  page.on("pageerror", (e) => summary.errors.push(e.message));

  const open = async (path, name) => {
    await page.goto(`${web}${path}`);
    await page.getByRole("heading", { level: 1 }).waitFor();
    if (path === "/" || path === "/kresna")
      await page
        .locator('.terrain[data-mode="3d"], .terrain[data-mode="flat"]')
        .waitFor({ timeout: 30_000 });
    const overflow = await page.evaluate(
      () =>
        document.documentElement.scrollWidth -
        document.documentElement.clientWidth,
    );
    check(`${name}: no sideways scroll`, overflow <= 0, { overflow });
    return (await page.locator("main").innerText()).replace(
      /[\u00a0\u202f]/g,
      " ",
    );
  };

  // Home: the replay starts on arrival and ends at the bake's last step and its own time.
  await open("/", "home");
  const slider = page.getByRole("slider", { name: home.figure.time });
  await page.waitForFunction(
    ([el, last]) => el.value === String(last),
    [await slider.elementHandle(), demo.max_steps],
    { timeout: 60_000 },
  );
  const moment = await slider.getAttribute("aria-valuetext");
  const hours = time.hours.replace("{{value}}", number(demo.horizon_min / 60));
  check(
    "home: the replay ends at the bake's time",
    moment.endsWith(` ${hours}`),
    {
      moment,
      hours,
    },
  );
  await page.screenshot({ path: join(out, "home.png"), fullPage: true });
  await page
    .locator(".home-figure")
    .screenshot({ path: join(out, "home-figure.png") });
  check(
    "home: draws the 0.4 bake only",
    requested.some((u) => u.includes("/terrain/kresna-demo/")) &&
      !requested.some((u) => u.includes("/terrain/kresna/")),
  );
  check(
    "home: no map tiles",
    !requested.some((u) => u.includes("tile.openstreetmap.org")),
  );

  const how = await open("/how-it-works", "how");
  check(
    "how: the 0.4 worked example",
    how.includes(number(0.016)) &&
      how.includes(number(0.13)) &&
      !how.includes(number(0.135)),
  );
  await page.screenshot({
    path: join(out, "how-it-works.png"),
    fullPage: true,
  });

  const method = await open("/method", "method");
  check(
    "method: not called provisional",
    !/provisional|временни/i.test(method),
  );
  // Whole sentences, not "0.2": a page also shows other numbers. The labels are written here, not
  // read from the texts, so a text that loses its model fails.
  const bg = args.locale === "bg";
  const said = (text, model) =>
    text
      .replaceAll("{{model}}", model)
      .replaceAll("{{laterModel}}", "0.3")
      .replaceAll("{{current}}", "0.4");
  const names = (page, text, model, label) =>
    label.test(said(text, model)) && page.includes(said(text, model));
  check(
    "method: names model 0.2 for the measurements, 0.3 for the fitted runs and 0.4 for the second test",
    names(
      method,
      methodText.lede,
      "0.2",
      bg
        ? /Сравнението между процесора и видеокартата, бързината и планираните симулации[^.]* с по-ранния модел 0\.2, а нагодените впоследствие – с по-ранния модел 0\.3.*Втората проверка[^.]* с калибрирания модел 0\.4/i
        : /comparison of processor and graphics card, the speed and the planned runs of the first Kresna test were measured with the earlier model 0\.2; the Kresna runs fitted afterwards, with the earlier model 0\.3.*second Kresna test was made with the calibrated model 0\.4/i,
    ) &&
      names(
        method,
        methodText.summary.same,
        "0.2",
        bg
          ? /^При по-ранния модел 0\.2 видеокартата изчисли точно същите карти/
          : /^With the earlier model 0\.2, the graphics card computed exactly the same maps/,
      ) &&
      names(
        method,
        methodText.summary.kresna,
        "0.2",
        bg
          ? /по-ранният модел 0\.2 .* калибрираният модел 0\.4 не издържа/i
          : /earlier model 0\.2 .* calibrated model 0\.4 failed/i,
      ),
  );
  await page.screenshot({ path: join(out, "method.png"), fullPage: true });

  requested.length = 0;
  const kresna = await open("/kresna", "kresna");
  check(
    "kresna: draws the 0.3 bake only",
    requested.some((u) => u.includes("/terrain/kresna/")) &&
      !requested.some((u) => u.includes("/terrain/kresna-demo/")),
  );
  // The caption sentence that names the model.
  const modelNote = texts("kresna")
    .kresna.figure.caption.split(/(?<=\.)\s+/)
    .find((sentence) => sentence.includes("{{model}}"));
  const caption = await page
    .locator(".kresna-controls .learn-caveat")
    .innerText();
  check(
    "kresna: the caption names model 0.3",
    names(
      caption,
      modelNote ?? "",
      "0.3",
      bg ? /по-ранният модел 0\.3/i : /earlier model 0\.3/i,
    ),
    { caption },
  );
  check(
    "kresna: names model 0.2 for the planned scores and 0.3 for the fitted one",
    names(
      kresna,
      texts("kresna").kresna.overlap.models,
      "0.2",
      bg
        ? /Планираните симулации, техните площи и оценки са от по-ранния модел 0\.2, а напаснатите след това – от по-ранния модел 0\.3/
        : /planned runs, their areas and their scores are from the earlier model 0\.2; the fitted runs are from the earlier model 0\.3/,
    ),
  );
  // The numbers of validation.md, Part 4, as a reader sees them.
  check(
    "kresna: reports the failed test of model 0.4",
    (bg
      ? /модел 0\.4 беше проверен.*достигна 16 от 96 .* е 0,06, .* поне 0,30/s
      : /model 0\.4 was tested.*reached 16 of 96 .* was 0\.06; .* at least 0\.30/s
    ).test(kresna),
  );
  await page.screenshot({ path: join(out, "kresna.png"), fullPage: true });

  check("no console errors", summary.errors.length === 0, summary.errors);
} catch (error) {
  check("the journey finished", false, String(error));
} finally {
  await browser.close();
}
summary.ok = summary.checks.every((c) => c.ok);
writeFileSync(join(out, "summary.json"), JSON.stringify(summary, null, 2));
console.log(`${summary.ok ? "PASS" : "FAIL"}\nEvidence: ${out}`);
if (!summary.ok) process.exitCode = 1;
