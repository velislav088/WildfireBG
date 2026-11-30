// SPDX-License-Identifier: GPL-3.0-or-later
// The spread model in JavaScript (T-091), term by term as sim/include/wildfire/model.hpp writes it.
// The deck uses it for the model slide and, in Task 9, for the in-deck simulation. It is a copy of
// the model for the browser, not the engine; the figures on the slides come from the engine.
(function (root) {
  'use strict';

  const WIND_COEFFICIENT = 0.07; // config/spread_model.yaml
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

  const model = { DR, DC, windCosTheta, slopeTan, ignitionP, WIND_COEFFICIENT, SLOPE_COEFFICIENT };
  root.Deck = root.Deck || {};
  root.Deck.lib = root.Deck.lib || {};
  root.Deck.lib.model = model;
  if (typeof module !== 'undefined') module.exports = model;
})(globalThis);
