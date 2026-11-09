// SPDX-License-Identifier: GPL-3.0-or-later
import { useEffect, useRef } from 'react';
import { useTranslation } from 'react-i18next';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import type { Point } from '../api/types';
import type { DecodedRaster } from './decoder';
import type { Bounds } from './bounds';
import { ApiError } from '../api/client';

interface Props {
  view: Bounds | null;
  point: Point | null;
  raster: DecodedRaster | null;
  opacity: number;
  onError: (error: unknown) => void;
  onSelect: (point: Point) => void;
}

export default function MapView({
  view,
  point,
  raster,
  opacity,
  onError,
  onSelect,
}: Props): JSX.Element {
  const { t } = useTranslation();
  const container = useRef<HTMLDivElement>(null);
  const map = useRef<L.Map | null>(null);
  const image = useRef<L.ImageOverlay | null>(null);
  useEffect(() => {
    if (!container.current) return;
    const instance = L.map(container.current, {
      center: [42.7, 25.5],
      zoom: 7,
      zoomControl: false,
      attributionControl: false,
    });
    map.current = instance;
    L.control
      .zoom({
        zoomInTitle: t('map.zoomIn'),
        zoomOutTitle: t('map.zoomOut'),
        zoomInText: t('map.zoomInSymbol'),
        zoomOutText: t('map.zoomOutSymbol'),
      })
      .addTo(instance);
    L.control.attribution({ prefix: false }).addTo(instance);
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: t('map.tilesAttribution'),
      maxZoom: 19,
    }).addTo(instance);
    instance.on('click', (event: L.LeafletMouseEvent) => {
      onSelect({ lat: event.latlng.lat, lon: event.latlng.lng });
    });
    const resize = new ResizeObserver(() => instance.invalidateSize());
    resize.observe(container.current);
    return () => {
      resize.disconnect();
      instance.remove();
      map.current = null;
    };
  }, [onSelect, t]);
  useEffect(() => {
    if (!view || !map.current) return;
    map.current.fitBounds(view, { maxZoom: 15 });
  }, [view]);
  useEffect(() => {
    if (!point || !map.current) return;
    const marker = L.circleMarker([point.lat, point.lon], {
      radius: 7,
      color: '#172e26',
      fillColor: '#ffffff',
      fillOpacity: 1,
      weight: 3,
    }).addTo(map.current);
    return () => {
      marker.remove();
    };
  }, [point]);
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
      context.putImageData(pixels, 0, 0);
      const layer = L.imageOverlay(canvas.toDataURL('image/png'), raster.bounds, {
        className: 'probability-image',
        interactive: false,
      }).addTo(map.current);
      image.current = layer;
      map.current.fitBounds(raster.bounds, { maxZoom: 17 });
      return () => {
        layer.remove();
        image.current = null;
      };
    } catch {
      onError(new ApiError('engine_error'));
    }
  }, [raster, onError]);
  useEffect(() => {
    image.current?.setOpacity(opacity);
  }, [opacity, raster]);
  return (
    <div
      ref={container}
      className="map"
      role="application"
      tabIndex={0}
      aria-label={t('map.label')}
    />
  );
}
