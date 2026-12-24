// SPDX-License-Identifier: GPL-3.0-or-later
// Every number of the three reading pages (T-067), with the repository file it is copied from.
// src/test/learn.test.tsx reads each file and fails if the number is not there with the same
// value, so a later change to a source is made here as well. No number is computed or rounded
// here: where a source gives none, the pages give none.

export const REPOSITORY = 'https://github.com/velislav088/WildfireBG';

/** The files the pages quote. The pages show the path and link to it on GitHub. */
export const SOURCES = {
  report: 'docs/report/report.md',
  benchmarks: 'docs/model/benchmarks.md',
  validation: 'docs/model/validation.md',
  plausibility: 'docs/model/plausibility.md',
  spreadModel: 'docs/model/spread-model.md',
  testing: 'docs/testing.md',
  architecture: 'docs/architecture.md',
  realTime: 'docs/decisions/ADR-0029-real-time-and-wind-series.md',
  calibration: 'docs/model/calibration.md',
} as const;
export type Source = keyof typeof SOURCES;

export function sourceUrl(source: Source): string {
  return `${REPOSITORY}/blob/main/${SOURCES[source]}`;
}

/** The model and the app (report sections 2 and 5; the wind range is the app's). */
export const MODEL = {
  cellMetres: 30,
  gridCells: 512,
  neighbours: 8,
  fuelClasses: 5,
  maxProbability: 0.95,
  /** The worked example of spread-model.md, under the live model. */
  grassCalm: 0.016,
  grassWind: 0.13,
  grassWindSpeed: 6,
  members: 500,
  windMin: 0,
  windMax: 30,
  /** The longest simulated time the run form offers: MAX_HORIZON_MIN of src/map/duration.ts. */
  horizonMaxMin: 720,
  undoSeconds: 8,
  historyRuns: 5,
  /** The report's example of a burn probability: 350 of 500 members is 0.70. */
  exampleBurned: 350,
  exampleOf: 500,
  examplePercent: 70,
} as const;

/**
 * What the model's speed is calibrated for (ADR-0029, items 1, 3 and 4): wind measured at 10 m, from
 * 2 to 12 m/s, uphill slopes up to 20°, and the speed cutoff of 240 m/min.
 */
export const CALIBRATION = {
  windHeight: 10,
  windMin: 2,
  windMax: 12,
  slopeMax: 20,
  cutoff: 240,
  /** Share of burnable cells steeper than slopeMax, per landscape (calibration.md). Not flagged
   *  per run. */
  steepKresnaPercent: 46,
  steepSyntheticPercent: 0,
} as const;

/**
 * Numbers that are definitions, not measurements, so no file is their source: the compass points,
 * the side of a hectare, the ends of the probability legend and of the overlap score. They are here
 * so that no number is typed into a page or a locale string.
 */
export const DEFINITIONS = {
  compass: [0, 90, 180, 270],
  east: 90,
  hectareSide: 100,
  legend: [0, 50, 100],
  overlapPerfect: 1,
  overlapNone: 0,
} as const;

/** CPU against GPU: equivalence and speed (report section 4, benchmarks.md). */
export const EQUIVALENCE = {
  scenarios: ['flat', 'wind', 'slope', 'mixed', 'kresna'] as const,
  seeds: [11, 22, 33],
  runs: 15,
  members: 500,
  tolerance: 0.01,
  maxDifference: 0,
  differingCells: 0,
  brokenLow: 0.16,
  brokenHigh: 0.23,
  brokenChangePercent: 5,
};

export const SPEED = {
  /** The synthetic-01 landscape at 6 m/s: one CPU thread against the RTX 5050 laptop GPU. */
  cpuSeconds: 5.15,
  gpuSeconds: 0.383,
  figureWind: 6,
  speedupLow: 9.8,
  speedupHigh: 13.4,
  rows: [
    { landscape: 'generated', wind: 6, cpu: 4.61, gpu: 0.347, speedup: 13.3 },
    { landscape: 'generated', wind: 0, cpu: 3.3, gpu: 0.276, speedup: 11.9 },
    { landscape: 'synthetic', wind: 6, cpu: 5.15, gpu: 0.383, speedup: 13.4 },
    { landscape: 'synthetic', wind: 0, cpu: 2.01, gpu: 0.205, speedup: 9.8 },
  ],
  steps: 400,
  runsForMedian: 5,
  /** The Kresna tile in the web app: engine time and the time the browser waited. */
  appEngineGpu: 1.26,
  appEngineCpu: 6.95,
  appBrowserGpu: 4.4,
  appBrowserCpu: 8.5,
} as const;

/**
 * The model behind the speed, the equal maps and the planned back-test runs (benchmarks.md, validation.md). A name,
 * not a number. Model 0.3 changed only the time shown for a step, so its results are the same
 * (spread-model.md, parameter history).
 */
export const MEASURED_MODEL = '0.2';

/** The Kresna Gorge fire of 2017 (report section 6, validation.md). */
export const KRESNA = {
  /** The model of the relief on /kresna (public/terrain/kresna) and of the fitted attempt. A name. */
  modelVersion: '0.3',
  year: 2017,
  /** The burn-probability threshold of the overlap scores. */
  threshold: 0.5,
  observedHa: 2175.6,
  /** The same area as the report's summary sentence gives it. */
  observedShortHa: 2175,
  referenceHa: 2111,
  thresholdShiftHa: 400,
  plannedRuns: 11,
  primaryWind: 6,
  primaryToward: 225,
  primarySteps: 400,
  primaryJaccard: 0,
  bestJaccard: 0.11,
  bestToward: 90,
  predictedLowHa: 2700,
  predictedHighHa: 3200,
  ignitionOffsetKm: 1,
  fittedRuns: 1512,
  fittedGpuSeconds: 241,
  fittedCpuSeconds: 2172,
  fittedJaccard: 0.23,
  areaUncertaintyPercent: 20,
  /** The year of the fuel map of the first test and of the fitted runs: after the fire. */
  fuelYear: 2019,
} as const;

/**
 * The second test on the same fire, of the live model, with rules fixed in advance (validation.md,
 * Part 4, the primary run). The model failed it. The run with the 2019 fuels is not here on
 * purpose: that map was made after the fire, so its score must not be read as accuracy.
 */
export const RETEST = {
  /** A name, not a number. */
  modelVersion: '0.4',
  date: '2026-12-24',
  hours: 48,
  hits: 16,
  detections: 96,
  /** The least a pass needed: this share of the detections (the pages say "half"). */
  passHitRate: 0.5,
  jaccard: 0.056,
  passJaccard: 0.3,
  /** Assuming that the fire never left its first detections. */
  noSpreadHits: 26,
  noSpreadJaccard: 0.07,
  /** The overpass with the most detections, 25 August 2017, 00:49 UTC. */
  overpassHours: 14,
  overpassReachKm: 0.95,
  overpassHits: 4,
  overpassDetections: 35,
  /** Hourly wind values below CALIBRATION.windMin. */
  windHoursBelow: 44,
  windHours: 49,
  fuelYear: 2016,
} as const;

/**
 * Test definitions on 3 December 2026, as docs/testing.md gave them that day (counted by
 * scripts/docs/testing_evidence.py); docs/submission/readiness.md quotes the same dated snapshot
 * and src/test/learn.test.tsx checks the two against each other. A snapshot does not move when a
 * test is added; docs/testing.md, which the page links, always has the current count. The
 * report's own table (section 8) is an earlier snapshot, of 2 December.
 */
export const TESTS = {
  date: '2026-12-03',
  rows: [
    { id: 'engine', count: 76 },
    { id: 'api', count: 178 },
    { id: 'web', count: 170 },
    { id: 'e2e', count: 73 },
    { id: 'deploy', count: 34 },
    { id: 'scripts', count: 178 },
  ],
  engineGpu: 13,
  engineEquivalence: 7,
  engineCpu: 63,
  axe: 14,
  total: 709,
} as const;
