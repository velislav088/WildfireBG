// SPDX-License-Identifier: GPL-3.0-or-later
import { useEffect, useId, useRef } from 'react';
import { useTranslation } from 'react-i18next';
import L from 'leaflet';
import type { Point } from '../api/types';
import type { DecodedRaster } from './decoder';
import type { Bounds } from './bounds';
import { ApiError } from '../api/client';
import CanvasOverlay from './CanvasOverlay';
import { applyFrame } from './frame';
import { windArrowMarker } from './windArrow';

interface Props {
  view: Bounds | null;
  /** True while the landscape list is loading, so the first tiles are those of its view. */
  viewPending?: boolean;
  point: Point | null;
  /** Degrees clockwise from north the wind blows toward; null when the field is not valid. */
  windToward?: number | null;
  raster: DecodedRaster | null;
  opacity: number;
  onError: (error: unknown) => void;
  onSelect: (point: Point) => void;
}

const BULGARIA: L.LatLngTuple = [42.7, 25.5];
const loaded = (instance: L.Map): boolean =>
  (instance as L.Map & { _loaded?: boolean })._loaded === true;

/**
 * On a wide screen the control panel floats over the left of the map. Frame a landscape in the
 * part that stays free, so it is not centred behind the panel. On a phone the panel is below
 * the map and nothing is reserved.
 */
const FRAME_GAP_PX = 24;

/** Left edge, in map pixels, of the part of the map the floating panel leaves free (0 on a phone). */
function freeLeft(): number {
  if (!window.matchMedia?.('(min-width: 761px)').matches) return 0;
  const panel = document.querySelector('.panel');
  if (!panel) return 0;
  const margin = parseFloat(getComputedStyle(panel).marginRight) || 0;
  return Math.max(0, Math.round(panel.getBoundingClientRect().right + margin));
}

function framing(): { paddingTopLeft?: L.PointTuple; paddingBottomRight?: L.PointTuple } {
  const left = freeLeft();
  if (left <= 0) return {};
  return {
    paddingTopLeft: [left + FRAME_GAP_PX, FRAME_GAP_PX],
    paddingBottomRight: [FRAME_GAP_PX, FRAME_GAP_PX],
  };
}

/**
 * The point a keyboard user selects with Enter or Space: the centre of the part of the map that
 * is not under the panel. It is the same point that framing() centres a landscape on, and the one
 * the crosshair marks (styles.css), so what the user sees is what is chosen.
 */
function unobscuredCentre(instance: L.Map): L.LatLng {
  const size = instance.getSize();
  return instance.containerPointToLatLng(L.point((freeLeft() + size.x) / 2, size.y / 2));
}

export default function MapView({
  view,
  viewPending = false,
  point,
  windToward = null,
  raster,
  opacity,
  onError,
  onSelect,
}: Props): JSX.Element {
  const { t } = useTranslation();
  const instructionsId = useId();
  const container = useRef<HTMLDivElement>(null);
  const map = useRef<L.Map | null>(null);
  const image = useRef<L.ImageOverlay | null>(null);
  const zoom = useRef<L.Control.Zoom | null>(null);
  const tiles = useRef<L.TileLayer | null>(null);
  // What the map is currently framed on, and whether the floating panel was reserved for. When the
  // layout crosses the phone/desktop breakpoint the free part of the map changes, so the same
  // target is framed again; a plain resize leaves the user's own pan and zoom alone.
  const target = useRef<{ bounds: Bounds; maxZoom: number } | null>(null);
  const reserved = useRef(false);
  const viewRef = useRef<Bounds | null>(view);
  viewRef.current = view;
  useEffect(() => {
    if (!container.current) return;
    // No initial view: tiles are requested only once the landscape's view (or the overview of
    // Bulgaria, when there is none) is known, so a phone does not load two sets of tiles.
    const instance = L.map(container.current, {
      zoomControl: false,
      attributionControl: false,
    });
    map.current = instance;
    zoom.current = L.control
      .zoom({
        zoomInTitle: '',
        zoomOutTitle: '',
      })
      .addTo(instance);
    L.control.attribution({ prefix: false }).addTo(instance);
    tiles.current = L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      maxZoom: 19,
    }).addTo(instance);
    instance.on('click', (event: L.LeafletMouseEvent) => {
      onSelect({ lat: event.latlng.lat, lon: event.latlng.lng });
    });
    const resize = new ResizeObserver(() => {
      instance.invalidateSize();
      const nowReserved = freeLeft() > 0;
      if (nowReserved === reserved.current) return;
      reserved.current = nowReserved;
      if (target.current && loaded(instance)) {
        instance.fitBounds(target.current.bounds, {
          maxZoom: target.current.maxZoom,
          animate: false,
          ...framing(),
        });
      }
    });
    resize.observe(container.current);
    return () => {
      resize.disconnect();
      instance.remove();
      map.current = null;
    };
  }, [onSelect]);
  useEffect(() => {
    const control = zoom.current?.getContainer();
    for (const [selector, key] of [
      ['.leaflet-control-zoom-in', 'map.zoomIn'],
      ['.leaflet-control-zoom-out', 'map.zoomOut'],
    ]) {
      const button = control?.querySelector(selector);
      button?.setAttribute('title', t(key));
      button?.setAttribute('aria-label', t(key));
    }
    if (tiles.current && map.current) {
      const previous = tiles.current.options.attribution;
      if (previous) map.current.attributionControl.removeAttribution(previous);
      tiles.current.options.attribution = t('map.tilesAttribution');
      map.current.attributionControl.addAttribution(t('map.tilesAttribution'));
    }
  }, [t]);
  useEffect(() => {
    const instance = map.current;
    if (!instance) return;
    if (view) {
      reserved.current = freeLeft() > 0;
      target.current = { bounds: view, maxZoom: 15 };
      instance.fitBounds(view, { maxZoom: 15, ...framing() });
    } else if (!viewPending && !loaded(instance)) {
      target.current = null;
      instance.setView(BULGARIA, 7);
    }
  }, [view, viewPending]);
  useEffect(() => {
    const instance = map.current;
    if (!instance || !view) return;
    // The tile's extent: a quiet outline that never takes clicks, so the whole map stays clickable.
    const outline = L.rectangle(view, {
      interactive: false,
      fill: false,
      weight: 2,
      dashArray: '6 6',
      className: 'landscape-extent',
    }).addTo(instance);
    return () => {
      outline.remove();
    };
  }, [view]);
  useEffect(() => {
    if (!point || !map.current) return;
    // Colours come from the theme (.ignition-marker in styles.css); these are fallbacks.
    const marker = L.circleMarker([point.lat, point.lon], {
      radius: 8,
      color: '#ffffff',
      fillColor: '#c53a12',
      fillOpacity: 1,
      weight: 3,
      className: 'ignition-marker',
    }).addTo(map.current);
    return () => {
      marker.remove();
    };
  }, [point]);
  useEffect(() => {
    // Decorative: no click, no focus, hidden from screen readers (src/map/windArrow.ts).
    if (!point || windToward === null || !map.current) return;
    const arrow = windArrowMarker(point, windToward).addTo(map.current);
    return () => {
      arrow.remove();
    };
  }, [point, windToward]);
  useEffect(() => {
    if (!raster || !map.current) return;
    try {
      const canvas = document.createElement('canvas');
      canvas.width = raster.width;
      canvas.height = raster.height;
      const context = canvas.getContext('2d');
      if (!context) throw new ApiError('engine_error');
      const pixels = context.createImageData(raster.width, raster.height);
      pixels.data.set(raster.rgba);
      // With an arrival-time raster the picture is a frame of the run: only the alpha channel
      // changes with the moment, so a frame costs one pass over the cells (T-053). Without one the
      // overlay is the static result.
      const frames = raster.frames;
      const paint = (): void => {
        if (frames) {
          applyFrame(
            raster.rgba,
            frames.arrival,
            raster.values,
            frames.timeline.maxSteps,
            // The readouts show the rounded step; the picture shows the same one.
            Math.round(frames.store.get()),
            pixels.data,
          );
        }
        context.putImageData(pixels, 0, 0);
      };
      paint();
      const layer = new CanvasOverlay(canvas, raster.bounds, {
        className: 'probability-image',
        interactive: false,
        alt: '',
      }).addTo(map.current);
      const unsubscribe = frames?.store.subscribe(paint);
      image.current = layer;
      reserved.current = freeLeft() > 0;
      target.current = { bounds: raster.bounds, maxZoom: 17 };
      map.current.fitBounds(raster.bounds, { maxZoom: 17, ...framing() });
      return () => {
        unsubscribe?.();
        layer.remove();
        image.current = null;
        target.current = viewRef.current ? { bounds: viewRef.current, maxZoom: 15 } : null;
      };
    } catch {
      onError(new ApiError('engine_error'));
    }
  }, [raster, onError]);
  useEffect(() => {
    image.current?.setOpacity(opacity);
  }, [opacity, raster]);
  return (
    <>
      <p id={instructionsId} className="map-help">
        {t('map.keyboardHelp')}
      </p>
      <div
        ref={container}
        className="map"
        role="application"
        tabIndex={0}
        aria-label={t('map.label')}
        aria-describedby={instructionsId}
        onKeyDown={(event) => {
          // Zoom buttons have their own keyboard handlers. Keep Leaflet arrow/+/- navigation.
          if (event.target !== event.currentTarget || !['Enter', ' '].includes(event.key)) return;
          event.preventDefault();
          const centre = map.current && loaded(map.current) ? unobscuredCentre(map.current) : null;
          if (centre) onSelect({ lat: centre.lat, lon: centre.lng });
        }}
      />
    </>
  );
}
