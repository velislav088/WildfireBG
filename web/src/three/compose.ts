// SPDX-License-Identifier: GPL-3.0-or-later
// The texture of the 3D views (T-088): the base map (hillshade over a fuel tint), the replay layer
// in the burn-probability colours, the ignition point and the observed 2017 scar. The 3D view
// drapes it over the relief; the flat view, used without WebGL or on a weak device, shows the same
// canvas, so both views say the same thing. No three.js here.
import { paintReplay, type Land, type Ring } from './land';

export interface Palette {
  dark: boolean;
  paper: string;
  ink: string;
  ember: string;
  side: string;
}

/** Reads the page's tokens in the current theme (web/DESIGN.md), through a hidden probe. */
export function readPalette(): Palette {
  const probe = document.createElement('i');
  probe.style.position = 'absolute';
  probe.style.visibility = 'hidden';
  document.body.appendChild(probe);
  const read = (token: string): string => {
    probe.style.color = `var(${token})`;
    return getComputedStyle(probe).color;
  };
  const palette = {
    paper: read('--paper'),
    ink: read('--ink'),
    ember: read('--ember'),
    side: read('--rule'),
    dark: false,
  };
  probe.remove();
  const rgb = palette.paper.match(/[\d.]+/g)?.map(Number) ?? [255, 255, 255];
  palette.dark = rgb[0]! + rgb[1]! + rgb[2]! < 300;
  return palette;
}

// Fuel classes as data colours, like the viridis ramp (DESIGN.md: data colours never appear in the
// chrome): non-burnable, grass, shrub, forest, low cropland.
const TINT = {
  light: [
    [214, 218, 212],
    [226, 230, 196],
    [205, 215, 176],
    [168, 196, 160],
    [234, 226, 198],
  ],
  dark: [
    [44, 48, 46],
    [56, 62, 48],
    [50, 60, 46],
    [36, 54, 42],
    [62, 58, 46],
  ],
} as const;

export function bakeBase(land: Land, dark: boolean): HTMLCanvasElement {
  const canvas = document.createElement('canvas');
  canvas.width = land.cols;
  canvas.height = land.rows;
  const g = canvas.getContext('2d')!;
  const image = g.createImageData(land.cols, land.rows);
  const tint = dark ? TINT.dark : TINT.light;
  for (let i = 0; i < land.rows * land.cols; i++) {
    const t = tint[land.fuel[i]!] ?? tint[0];
    const s = dark ? 0.55 + 0.75 * land.shade[i]! : 0.62 + 0.5 * land.shade[i]!;
    image.data[i * 4] = t[0] * s;
    image.data[i * 4 + 1] = t[1] * s;
    image.data[i * 4 + 2] = t[2] * s;
    image.data[i * 4 + 3] = 255;
  }
  g.putImageData(image, 0, 0);
  return canvas;
}

export interface Layers {
  step: number;
  scar: boolean;
  ignition: boolean;
  /** A run's result from the map page, already in the burn-probability colours, on the same extent. */
  result?: { source: CanvasImageSource; opacity: number } | null;
}

/** Draws the scar rings, in cell units multiplied by `scale`. Each point is [row, column]. */
function drawRings(g: CanvasRenderingContext2D, rings: Ring[], scale: number): void {
  g.beginPath();
  for (const ring of rings) {
    ring.forEach(([r, c], i) =>
      i ? g.lineTo(c * scale, r * scale) : g.moveTo(c * scale, r * scale),
    );
    g.closePath();
  }
}

/**
 * One composite canvas, `scale` pixels a cell. Returns the cells the replay shows, so the caller
 * can report the area.
 */
export class Composer {
  readonly canvas = document.createElement('canvas');
  private readonly overlay = document.createElement('canvas');
  private readonly image: ImageData;
  private base: HTMLCanvasElement;
  palette: Palette;
  shown = 0;

  constructor(
    readonly land: Land,
    readonly scale = 4,
  ) {
    this.canvas.width = land.cols * scale;
    this.canvas.height = land.rows * scale;
    this.overlay.width = land.cols;
    this.overlay.height = land.rows;
    this.image = this.overlay.getContext('2d')!.createImageData(land.cols, land.rows);
    this.palette = readPalette();
    this.base = bakeBase(land, this.palette.dark);
  }

  retheme(): void {
    this.palette = readPalette();
    this.base = bakeBase(this.land, this.palette.dark);
  }

  draw(layers: Layers): void {
    const { land, scale, palette } = this;
    const g = this.canvas.getContext('2d')!;
    g.imageSmoothingEnabled = true;
    g.drawImage(this.base, 0, 0, this.canvas.width, this.canvas.height);
    this.shown = paintReplay(land, layers.step, this.image.data);
    this.overlay.getContext('2d')!.putImageData(this.image, 0, 0);
    g.drawImage(this.overlay, 0, 0, this.canvas.width, this.canvas.height);
    if (layers.result) {
      g.save();
      g.globalAlpha = layers.result.opacity;
      g.drawImage(layers.result.source, 0, 0, this.canvas.width, this.canvas.height);
      g.restore();
    }
    if (layers.scar) {
      g.save();
      drawRings(g, land.meta.scar.rings, scale);
      g.setLineDash([3 * scale, 2 * scale]);
      g.lineWidth = scale * 0.9;
      g.strokeStyle = palette.ink;
      g.stroke();
      g.restore();
    }
    if (layers.ignition) {
      const { row, col } = land.meta.ignition;
      g.beginPath();
      g.arc((col + 0.5) * scale, (row + 0.5) * scale, scale * 2.4, 0, Math.PI * 2);
      g.fillStyle = palette.ember;
      g.fill();
      g.lineWidth = scale * 0.8;
      g.strokeStyle = palette.paper;
      g.stroke();
    }
  }
}
