// SPDX-License-Identifier: GPL-3.0-or-later
// The relief on the map page (T-088): for a landscape with a baked relief (cells.ts), the map's
// stage can show the terrain in 3D instead of the flat map. A click on the relief chooses the
// ignition point; the run's result, in the same colours as the map overlay, is draped over it and
// follows the time control. The flat Leaflet map stays the default without WebGL and the way to
// choose a point from the keyboard. This module is loaded on demand; three.js loads after it.
import { useCallback, useEffect, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import type { Point } from '../api/types';
import type { DecodedRaster } from '../map/decoder';
import { applyFrame } from '../map/frame';
import { cellToPoint, pointToPosition, reliefGrid, type Cell, type ReliefGrid } from './cells';
import { Composer } from './compose';
import { canUse3d, loadLand, type Land } from './land';
import type TerrainViewType from './TerrainView';

interface Props {
  landscape: string;
  /** The landscape's own grid, which the baked relief halves. */
  rows: number;
  cols: number;
  point: Point | null;
  windSpeed: number | null;
  windToward: number | null;
  raster: DecodedRaster | null;
  opacity: number;
  onSelect: (point: Point) => void;
  /** No WebGL, or the relief could not load: the page goes back to the flat map. */
  onUnavailable: () => void;
}

export default function MapRelief(props: Props): JSX.Element {
  const { landscape, point, windSpeed, windToward, raster, opacity } = props;
  const { t } = useTranslation();
  const host = useRef<HTMLDivElement>(null);
  const composer = useRef<Composer | null>(null);
  const view = useRef<TerrainViewType | null>(null);
  const result = useRef<HTMLCanvasElement | null>(null);
  const [land, setLand] = useState<Land | null>(null);
  const latest = useRef(props);
  latest.current = props;

  const paint = useCallback((): void => {
    const c = composer.current;
    if (!c) return;
    c.draw({
      step: -1,
      scar: false,
      ignition: false,
      result: result.current ? { source: result.current, opacity: latest.current.opacity } : null,
    });
    view.current?.refresh();
  }, []);

  // Build the relief once per landscape.
  useEffect(() => {
    let cancelled = false;
    if (!canUse3d()) {
      latest.current.onUnavailable();
      return;
    }
    void (async () => {
      try {
        const loaded = await loadLand(landscape);
        if (!reliefGrid(loaded.meta)) throw new Error('The relief is not in UTM.');
        const { default: TerrainView } = await import('./TerrainView');
        if (cancelled || !host.current) return;
        composer.current = new Composer(loaded);
        view.current = new TerrainView(host.current, loaded, composer.current, {
          zoom: true,
          onPick: (cell) => {
            const now = latest.current;
            now.onSelect(landscapePoint(loaded, now.rows, now.cols, cell));
          },
        });
        setLand(loaded);
      } catch {
        if (!cancelled) latest.current.onUnavailable();
      }
    })();
    return () => {
      cancelled = true;
      view.current?.dispose();
      view.current = null;
      composer.current = null;
      setLand(null);
    };
  }, [landscape]);

  // The run's result: its colours, and at each moment of the time control only the cells the fire
  // has reached, as on the flat map (map/frame.ts).
  useEffect(() => {
    if (!land) return;
    if (!raster) {
      result.current = null;
      paint();
      return;
    }
    const canvas = document.createElement('canvas');
    canvas.width = raster.width;
    canvas.height = raster.height;
    const g = canvas.getContext('2d');
    if (!g) return;
    const image = g.createImageData(raster.width, raster.height);
    image.data.set(raster.rgba);
    result.current = canvas;
    const frames = raster.frames;
    let queued = 0;
    const draw = (): void => {
      queued = 0;
      if (frames) {
        applyFrame(
          raster.rgba,
          frames.arrival,
          raster.values,
          frames.timeline.maxSteps,
          Math.round(frames.store.get()),
          image.data,
        );
      }
      g.putImageData(image, 0, 0);
      paint();
    };
    draw();
    const unsubscribe = frames?.store.subscribe(() => {
      if (!queued) queued = requestAnimationFrame(draw);
    });
    return () => {
      unsubscribe?.();
      if (queued) cancelAnimationFrame(queued);
    };
  }, [land, raster, paint]);

  useEffect(() => {
    paint();
  }, [opacity, paint]);

  useEffect(() => {
    if (!land) return;
    const grid = reliefGrid(land.meta) as ReliefGrid;
    view.current?.setIgnition(point ? pointToPosition(grid, point) : null);
  }, [land, point]);

  useEffect(() => {
    if (land) view.current?.setWind(windSpeed, windToward);
  }, [land, windSpeed, windToward]);

  // The theme: the page's choice (data-theme) or the system's.
  useEffect(() => {
    if (!land) return;
    const retheme = (): void => {
      composer.current?.retheme();
      view.current?.retheme();
      paint();
    };
    const observer = new MutationObserver(retheme);
    observer.observe(document.documentElement, {
      attributes: true,
      attributeFilter: ['data-theme'],
    });
    const media = window.matchMedia('(prefers-color-scheme: dark)');
    media.addEventListener('change', retheme);
    return () => {
      observer.disconnect();
      media.removeEventListener('change', retheme);
    };
  }, [land, paint]);

  return (
    <div
      ref={host}
      className={`terrain map-relief${land ? ' terrain-3d' : ''}`}
      role="img"
      aria-label={t('relief.label')}
      data-mode={land ? '3d' : 'loading'}
    >
      {!land && <p className="terrain-fallback">{t('relief.loading')}</p>}
    </div>
  );
}

/** The switch between the flat map and the relief, shown only where WebGL is there. */
export function ReliefSwitch({
  on,
  onChange,
}: {
  on: boolean;
  onChange: (on: boolean) => void;
}): JSX.Element | null {
  const { t } = useTranslation();
  const [able] = useState(canUse3d);
  if (!able) return null;
  return (
    <div className="relief-switch" role="group" aria-label={t('relief.switch')}>
      <button type="button" aria-pressed={!on} onClick={() => onChange(false)}>
        {t('relief.flat')}
      </button>
      <button type="button" aria-pressed={on} onClick={() => onChange(true)}>
        {t('relief.relief')}
      </button>
    </div>
  );
}

/** Chooses the ignition point assumed for the 2017 fire, the one the deck and /kresna use. */
export function ReliefIgnition({
  landscape,
  rows,
  cols,
  disabled,
  onSelect,
}: {
  landscape: string;
  /** The landscape's own grid, which the baked relief halves. */
  rows: number;
  cols: number;
  disabled: boolean;
  onSelect: (point: Point) => void;
}): JSX.Element | null {
  const { t } = useTranslation();
  const [land, setLand] = useState<Land | null>(null);
  useEffect(() => {
    let cancelled = false;
    loadLand(landscape)
      .then((loaded) => {
        if (!cancelled) setLand(loaded);
      })
      .catch(() => undefined);
    return () => {
      cancelled = true;
    };
  }, [landscape]);
  if (!land || !reliefGrid(land.meta)) return null;
  return (
    <button
      type="button"
      className="quiet-button relief-ignition"
      disabled={disabled}
      onClick={() => onSelect(landscapePoint(land, rows, cols, land.meta.ignition))}
    >
      {t('relief.use2017')}
    </button>
  );
}

/**
 * A cell of the relief as a point on the landscape's own grid. The bake halves the grid, so the
 * centre of a relief cell is a corner of four landscape cells; the point is put in the north-west
 * one's centre, so the engine never has to choose between two cells.
 */
function landscapePoint(land: Land, rows: number, cols: number, cell: Cell): Point {
  const grid = reliefGrid(land.meta, rows, cols) as ReliefGrid;
  const fr = rows / land.rows;
  const fc = cols / land.cols;
  return cellToPoint(grid, {
    row: Math.floor(cell.row * fr + (fr - 1) / 2),
    col: Math.floor(cell.col * fc + (fc - 1) / 2),
  });
}
