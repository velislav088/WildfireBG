// SPDX-License-Identifier: GPL-3.0-or-later
// A landscape in relief (T-088). The poster (a still of the same run) is the first paint and stays
// as the fallback when the data cannot load. Then the baked terrain loads, and with WebGL on a
// capable device three.js is imported on demand (TerrainView.ts); without it the same texture is
// drawn flat. The relief turns and its ignition pulses only while `moving` (the replay plays), and
// never under reduced motion; the replay step is the parent's. Without a poster, a load that fails
// leaves the `fallback` sentence in its place.
import { useEffect, useRef, useState } from 'react';
import { Composer, type Layers } from './compose';
import { canUse3d, loadLand, type Land } from './land';
import type TerrainViewType from './TerrainView';

export type TerrainMode = 'loading' | '3d' | 'flat' | 'poster';

export interface TerrainProps {
  layers: Layers;
  /** The bake to draw: a folder of public/terrain/. */
  land?: string;
  poster?: string;
  /** Shown when the data cannot load and there is no poster. */
  fallback?: string;
  label: string;
  /** Turn and pulse while true: the replay is playing. */
  moving?: boolean;
  /** Force the flat view, as a test or a weak device would get it. */
  flat?: boolean;
  onReady?: (land: Land, mode: TerrainMode) => void;
  onShown?: (cells: number) => void;
  onPick?: (cell: { row: number; col: number }) => void;
  className?: string;
}

function drawFlat(canvas: HTMLCanvasElement, composer: Composer): void {
  const host = canvas.parentElement;
  if (!host) return;
  const w = host.clientWidth;
  const h = host.clientHeight;
  if (!w || !h) return;
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  canvas.width = w * dpr;
  canvas.height = h * dpr;
  const g = canvas.getContext('2d')!;
  g.setTransform(dpr, 0, 0, dpr, 0, 0);
  g.clearRect(0, 0, w, h);
  const s = Math.min(w / composer.canvas.width, h / composer.canvas.height);
  const dw = composer.canvas.width * s;
  const dh = composer.canvas.height * s;
  g.drawImage(composer.canvas, (w - dw) / 2, (h - dh) / 2, dw, dh);
}

export default function Terrain({
  layers,
  land = 'kresna',
  poster,
  fallback,
  label,
  moving = false,
  flat = false,
  onReady,
  onShown,
  onPick,
  className,
}: TerrainProps): JSX.Element {
  const host = useRef<HTMLDivElement>(null);
  const flatCanvas = useRef<HTMLCanvasElement>(null);
  const composer = useRef<Composer | null>(null);
  const view = useRef<TerrainViewType | null>(null);
  // An object, new for each bake: when "loading" and the next mode arrive in one update, the mode is
  // unchanged but the object is not, so the effects below still run and paint the new bake.
  const [state, setState] = useState<{ mode: TerrainMode }>({ mode: 'loading' });
  const { mode } = state;
  const latest = useRef({ layers, onReady, onShown, onPick, moving });
  latest.current = { layers, onReady, onShown, onPick, moving };

  const paint = (): void => {
    const c = composer.current;
    if (!c) return;
    c.draw(latest.current.layers);
    latest.current.onShown?.(c.shown);
    if (view.current) view.current.refresh();
    else if (flatCanvas.current) drawFlat(flatCanvas.current, c);
  };

  // Load each bake once, after the first paint.
  useEffect(() => {
    let cancelled = false;
    // A new bake: the old picture goes, and the effects below run again when the new one is ready.
    setState({ mode: 'loading' });
    const start = async (): Promise<void> => {
      try {
        const loaded = await loadLand(land);
        if (cancelled || !host.current) return;
        composer.current = new Composer(loaded);
        let next: TerrainMode = 'flat';
        if (!flat && canUse3d()) {
          try {
            const { default: TerrainView } = await import('./TerrainView');
            if (cancelled || !host.current) return;
            view.current = new TerrainView(host.current, loaded, composer.current, {
              motion: latest.current.moving,
              onPick: (cell) => latest.current.onPick?.(cell),
            });
            next = '3d';
          } catch {
            next = 'flat';
          }
        }
        if (cancelled) return;
        setState({ mode: next });
        latest.current.onReady?.(loaded, next);
      } catch {
        if (!cancelled) setState({ mode: 'poster' });
      }
    };
    const idle = window.requestIdleCallback ?? ((fn: () => void) => window.setTimeout(fn, 1));
    idle(() => void start());
    return () => {
      cancelled = true;
      view.current?.dispose();
      view.current = null;
      composer.current = null;
    };
    // The view is built once per bake; options are read through `latest`.
  }, [flat, land]);

  // Play and pause.
  useEffect(() => {
    view.current?.setMotion(moving);
  }, [moving, state]);

  // Redraw when the layers or the mode change.
  useEffect(() => {
    if (mode === '3d' || mode === 'flat') paint();
  }, [state, mode, layers.step, layers.scar, layers.ignition]);

  // The flat view follows the size of its box.
  useEffect(() => {
    if (mode !== 'flat' || !host.current) return;
    const observer = new ResizeObserver(() => {
      if (flatCanvas.current && composer.current) drawFlat(flatCanvas.current, composer.current);
    });
    observer.observe(host.current);
    return () => observer.disconnect();
  }, [state, mode]);

  // The theme: the page's choice (data-theme) or the system's.
  useEffect(() => {
    if (mode !== '3d' && mode !== 'flat') return;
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
  }, [state, mode]);

  const live = mode === '3d' || mode === 'flat';
  // A failed load with no poster shows a sentence, which a screen reader must read: no img role.
  const failed = !poster && mode === 'poster' && Boolean(fallback);
  return (
    <div
      ref={host}
      className={`terrain terrain-${mode}${className ? ` ${className}` : ''}`}
      role={failed ? undefined : 'img'}
      aria-label={failed ? undefined : label}
      data-mode={mode}
    >
      {poster && !live ? (
        <img className="terrain-poster" src={poster} alt="" decoding="async" />
      ) : null}
      {failed ? <p className="terrain-fallback">{fallback}</p> : null}
      {mode === 'flat' ? <canvas ref={flatCanvas} className="terrain-canvas" /> : null}
    </div>
  );
}
