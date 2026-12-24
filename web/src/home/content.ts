// SPDX-License-Identifier: GPL-3.0-or-later
// Every number and link on the home page, in one place. Each number is a number of
// docs/report/report.md with the same value (src/test/home.test.tsx reads the report and
// checks it), so a later change to the report is made here and nowhere else.
export const FACTS = {
  /** Members of the ensemble in the web app (report section 2). */
  members: 500,
  /** Speed-up of the CUDA engine over one CPU thread, RTX 5050 laptop GPU (report section 4).
   *  Measured on the generated and synthetic-01 test landscapes, so the text says so (T-095); on
   *  the real Kresna tile the gap is smaller (docs/testing.md). */
  speedupLow: 9.8,
  speedupHigh: 13.4,
  /** CPU and CUDA runs compared, and the largest difference found (report section 4). */
  equivalenceRuns: 15,
  equivalenceDifference: 0,
  /** What the CPU and CUDA test of the live model allows (docs/model/calibration.md). */
  equivalenceTolerance: 0.01,
  /** The model the speed, the equal maps and the Kresna scores were measured on
   *  (docs/model/benchmarks.md, docs/model/validation.md). A name. */
  earlierModel: '0.2',
  /** The comparison with the Kresna fire of 2017 (report section 6). */
  predictedLowHa: 2700,
  predictedHighHa: 3200,
  observedHa: 2175,
  overlapPrimary: 0,
  overlapBest: 0.11,
  /** The later test of the live model on the same fire, which it failed (docs/model/validation.md,
   *  Part 4). */
  retestHits: 16,
  retestDetections: 96,
} as const;

/** The hero figure: a run of the live model, with the numbers of its bake
 *  (public/terrain/kresna-demo/meta.json; src/test/home.test.tsx compares the two). */
export const DEMO = {
  members: 500,
  windSpeed: 6,
  windToward: 225,
  hours: 3,
} as const;

const REPOSITORY = 'https://github.com/velislav088/WildfireBG';
export const LINKS = {
  source: REPOSITORY,
  report: `${REPOSITORY}/blob/main/docs/report/report.md`,
  data: `${REPOSITORY}/blob/main/docs/data/ATTRIBUTION.md`,
  licence: `${REPOSITORY}/blob/main/LICENSE`,
  /** The API's own interactive documentation, served by the API on the same host (deploy/Caddyfile). */
  api: '/docs',
} as const;
