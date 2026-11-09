// SPDX-License-Identifier: GPL-3.0-or-later
export type RGBA = [number, number, number, number];
// Viridis: perceptually ordered lightness, including for common colour vision deficiencies.
// Keep these stops shared by the raster and numeric legend.
const stops = [
  [68, 1, 84],
  [59, 82, 139],
  [33, 145, 140],
  [94, 201, 98],
  [253, 231, 37],
] as const;

export function colorRamp(probability: number): RGBA {
  if (!Number.isFinite(probability) || probability < 0 || probability > 1) {
    throw new RangeError('Invalid burn probability');
  }
  if (probability === 0) return [0, 0, 0, 0];
  const position = probability * (stops.length - 1);
  const index = Math.min(Math.floor(position), stops.length - 2);
  const fraction = position - index;
  const channels = stops[index].map((value, channel) =>
    Math.round(value + (stops[index + 1][channel] - value) * fraction),
  );
  return [channels[0], channels[1], channels[2], 255];
}

export const legendGradient = `linear-gradient(to right, ${stops
  .map((_, index) => {
    const value = index / (stops.length - 1);
    // Zero transparency has its own legend swatch; the continuous bar represents p > 0.
    const [r, g, b, alpha] = colorRamp(value || Number.EPSILON);
    return `rgba(${r}, ${g}, ${b}, ${alpha / 255}) ${value * 100}%`;
  })
  .join(', ')})`;
