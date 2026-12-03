// SPDX-License-Identifier: GPL-3.0-or-later
// The wind arrow drawn on the map at the ignition point (T-035). It shows the direction the wind
// blows toward, in degrees clockwise from north, which is the way the overlay then stretches.
// It is decorative: the same direction is given in words by the compass and the field notes.
import L from 'leaflet';
import './wind.css';

/** The arrow is drawn in a box this many pixels wide, centred on the ignition point. */
const BOX = 96;
/** Where the shaft starts and the tip ends, measured from the centre. The ignition marker is
 *  about 11 px in radius, so the arrow starts outside it and never covers it. */
const TAIL = 18;
const TIP = 44;

/** Where the tip is relative to the centre, in screen pixels (x to the east, y down). */
export function tipOffset(towardDeg: number): { x: number; y: number } {
  const angle = (towardDeg * Math.PI) / 180;
  return { x: Math.sin(angle) * TIP, y: -Math.cos(angle) * TIP };
}

export function windArrowIcon(towardDeg: number): L.DivIcon {
  const half = BOX / 2;
  const shape = `M0 ${-TAIL}V${-TIP + 6}M-7 ${-TIP + 14}L0 ${-TIP + 4}L7 ${-TIP + 14}`;
  // The SVG transform attribute turns the arrow about the centre of the viewBox. It is not an
  // inline style, which the site's Content-Security-Policy refuses (docs/security.md).
  const svg =
    `<svg class="wind-arrow-svg" viewBox="${-half} ${-half} ${BOX} ${BOX}" width="${BOX}" height="${BOX}" ` +
    `aria-hidden="true" focusable="false">` +
    `<g transform="rotate(${towardDeg})">` +
    `<path class="wind-arrow-halo" d="${shape}"/>` +
    `<path class="wind-arrow-line" d="${shape}"/>` +
    `<circle class="wind-arrow-tip" cx="0" cy="${-TIP}" r="1"/>` +
    `</g></svg>`;
  return L.divIcon({
    className: 'wind-arrow',
    html: svg,
    iconSize: [BOX, BOX],
    iconAnchor: [half, half],
  });
}

/** An arrow marker that takes no clicks, no focus and no screen-reader attention. */
export function windArrowMarker(point: { lat: number; lon: number }, towardDeg: number): L.Marker {
  return L.marker([point.lat, point.lon], {
    icon: windArrowIcon(towardDeg),
    interactive: false,
    keyboard: false,
    zIndexOffset: -1000,
  });
}
