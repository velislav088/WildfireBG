// SPDX-License-Identifier: GPL-3.0-or-later
// The spread model in JavaScript (T-091), term by term as sim/include/wildfire/model.hpp writes it.
// The deck uses it for the model slide and, in Task 9, for the in-deck simulation. It is a copy of
// the model for the browser, not the engine; the figures on the slides come from the engine.
// It is model 0.3-provisional (config/spread_model-0.3.yaml), the deck's record of the tournament; the
// live model is 0.4-calibrated (docs/model/calibration.md).
(function (root) {
  'use strict';

  const WIND_COEFFICIENT = 0.07; // config/spread_model-0.3.yaml
  const SLOPE_COEFFICIENT = 1.5;
  const MAX_SLOPE_TAN = 1.7320508075688772;

  // Neighbour order N, NE, E, SE, S, SW, W, NW; rows grow southward.
  const DR = [-1, -1, 0, 1, 1, 1, 0, -1];
  const DC = [0, 1, 1, 1, 0, -1, -1, -1];

  function windCosTheta(towardDeg, n) {
    const phi = towardDeg * (Math.PI / 180);
    const length = n & 1 ? Math.SQRT2 : 1;
    return (DC[n] * Math.sin(phi) + -DR[n] * Math.cos(phi)) / length;
  }

  function slopeTan(elevationFrom, elevationTo, distance) {
    const t = (elevationTo - elevationFrom) / distance;
    return Math.max(-MAX_SLOPE_TAN, Math.min(MAX_SLOPE_TAN, t));
  }

  // p = clamp(base * moisture * exp(kw * V * cos theta) * exp(ks * tan s), 0, cap)
  function ignitionP({ base, moisture, speed, towardDeg, n, tanS, cap = 0.95, windCoefficient = WIND_COEFFICIENT,
    slopeCoefficient = SLOPE_COEFFICIENT }) {
    const wind = Math.exp(windCoefficient * speed * windCosTheta(towardDeg, n));
    const slope = Math.exp(slopeCoefficient * tanS);
    const p = base * moisture * wind * slope;
    return Math.max(0, Math.min(cap, p));
  }

  // ---- 64-bit arithmetic on [hi, lo] uint32 pairs, for the counter-based draws (ADR-0013) ----

  // The low 64 bits of a * b.
  function mul64(ah, al, bh, bl) {
    const a0 = al & 0xffff;
    const a1 = al >>> 16;
    const b0 = bl & 0xffff;
    const b1 = bl >>> 16;
    let t = a0 * b0;
    const w0 = t & 0xffff;
    t = a1 * b0 + (t >>> 16);
    const w1 = t & 0xffff;
    const w2 = Math.floor(t / 65536);
    t = a0 * b1 + w1;
    const lo = (((t & 0xffff) << 16) | w0) >>> 0;
    const carry = a1 * b1 + w2 + Math.floor(t / 65536);
    const hi = (carry + Math.imul(ah, bl) + Math.imul(al, bh)) >>> 0;
    return [hi, lo];
  }

  // z ^ (z >> s) for 27 <= s < 32
  function xorShift(h, l, s) {
    return [(h ^ (h >>> s)) >>> 0, (l ^ ((l >>> s) | (h << (32 - s)))) >>> 0];
  }

  // splitmix64's finaliser (model.hpp mix64).
  function mix64Pair(h, l) {
    let z = xorShift(h, l, 30);
    z = mul64(z[0], z[1], 0xbf58476d, 0x1ce4e5b9);
    z = xorShift(z[0], z[1], 27);
    z = mul64(z[0], z[1], 0x94d049bb, 0x133111eb);
    return xorShift(z[0], z[1], 31);
  }

  // derive_seed(S, k) = mix64(S + (k + 1) * gamma); S may be a BigInt or a Number.
  function deriveSeed(seed, k) {
    const M = (1n << 64n) - 1n;
    const s = (BigInt(seed) + (BigInt(k) + 1n) * 0x9e3779b97f4a7c15n) & M;
    return mix64Pair(Number(s >> 32n), Number(s & 0xffffffffn));
  }

  // u = uniform53(mix64(memberSeed XOR mix64(counter + 1))); counter < 2^53.
  function counterUniform(seed, counter) {
    const c = counter + 1;
    const m = mix64Pair(Math.floor(c / 4294967296) >>> 0, c >>> 0);
    const z = mix64Pair((seed[0] ^ m[0]) >>> 0, (seed[1] ^ m[1]) >>> 0);
    return (z[0] * 2097152 + (z[1] >>> 11)) * 1.1102230246251565e-16; // top 53 bits times 2^-53
  }

  // ---- One member, as sim/src/engine_cpu.cpp runs it ----
  //
  // land: { elevation: Float32Array, fuel: Uint8Array, rows, cols, cellSize }
  // config: { windCoefficient, slopeCoefficient, moisture, cap, fuel: { code: { base, burnSteps } } }
  // Returns the arrival step of every cell (-1 never; the ignition is 0).
  function runMember(land, config, { ignition, wind, seed, member, maxSteps }) {
    const { elevation, fuel, rows, cols, cellSize } = land;
    const cells = rows * cols;
    const memberSeed = deriveSeed(seed, member);
    const W = DR.map((_, n) => Math.exp(config.windCoefficient * wind.speed * windCosTheta(wind.towardDeg, n)));
    const dist = DR.map((_, n) => (n & 1 ? cellSize * 1.4142135623730951 : cellSize));
    const btm = new Float64Array(256);
    const steps = new Int32Array(256);
    for (const [code, f] of Object.entries(config.fuel)) {
      btm[code] = f.base * config.moisture;
      steps[code] = f.burnSteps;
    }
    const arrival = new Int16Array(cells).fill(-1);
    const status = new Uint8Array(cells); // 0 unburned, 1 burning, 2 burned
    const countdown = new Int32Array(cells);
    const start = ignition.row * cols + ignition.col;
    status[start] = 1;
    countdown[start] = steps[fuel[start]];
    arrival[start] = 0;
    let burning = [start];
    for (let t = 1; t <= maxSteps && burning.length; t++) {
      const still = [];
      for (const i of burning) {
        if (--countdown[i] <= 0) status[i] = 2;
        else still.push(i);
      }
      const ignited = [];
      const base = t * cells;
      for (const i of still) {
        const row = (i / cols) | 0;
        const col = i - row * cols;
        const ei = elevation[i];
        for (let n = 0; n < 8; n++) {
          const nr = row + DR[n];
          const nc = col + DC[n];
          if (nr < 0 || nr >= rows || nc < 0 || nc >= cols) continue;
          const j = nr * cols + nc;
          if (status[j] !== 0) continue;
          const s = Math.exp(config.slopeCoefficient * slopeTan(ei, elevation[j], dist[n]));
          let p = btm[fuel[j]] * 1.0 * W[n] * s;
          if (p < 0) p = 0;
          if (p > config.cap) p = config.cap;
          if (p <= 0) continue;
          if (counterUniform(memberSeed, (base + i) * 8 + n) < p) ignited.push(j);
        }
      }
      for (const j of ignited) {
        if (status[j] !== 0) continue;
        status[j] = 1;
        countdown[j] = steps[fuel[j]];
        arrival[j] = t;
        still.push(j);
      }
      burning = still;
    }
    return arrival;
  }

  // The config of runMember from meta.json's "model" block (the engine's spread_model.yaml).
  function configFromMeta(m) {
    const fuel = {};
    for (const [code, f] of Object.entries(m.fuel)) fuel[code] = { base: f.base_ignition, burnSteps: f.burn_steps };
    return {
      windCoefficient: m.wind_coefficient,
      slopeCoefficient: m.slope_coefficient,
      moisture: m.fuel_moisture_fraction,
      cap: m.max_ignition_probability,
      fuel,
    };
  }

  const model = {
    configFromMeta,
    DR, DC, windCosTheta, slopeTan, ignitionP, WIND_COEFFICIENT, SLOPE_COEFFICIENT,
    mul64, mix64Pair, deriveSeed, counterUniform, runMember,
  };
  root.Deck = root.Deck || {};
  root.Deck.lib = root.Deck.lib || {};
  root.Deck.lib.model = model;
  if (typeof module !== 'undefined') module.exports = model;
})(globalThis);
