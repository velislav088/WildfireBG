// SPDX-License-Identifier: GPL-3.0-or-later
import { useEffect, useRef } from 'react';
import { useTranslation } from 'react-i18next';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import type { Point, Result } from '../api/types';

interface Props {
  point: Point | null;
  result: Result | null;
  onSelect: (point: Point) => void;
}

export default function MapView({ point, result, onSelect }: Props): JSX.Element {
  const { t } = useTranslation();
  const container = useRef<HTMLDivElement>(null);
  const map = useRef<L.Map | null>(null);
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
    if (!result || !map.current) return;
    const { lat, lon } = result.grid.origin;
    const square = L.rectangle(
      [
        [lat - 0.05, lon],
        [lat, lon + 0.05],
      ],
      {
        color: '#d47f19',
        fillOpacity: 0.6,
        weight: 1,
      },
    ).addTo(map.current);
    map.current.fitBounds(square.getBounds(), { maxZoom: 12 });
    return () => {
      square.remove();
    };
  }, [result]);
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
