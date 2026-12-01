// SPDX-License-Identifier: GPL-3.0-or-later
import L from 'leaflet';

type WithImage = L.ImageOverlay & { _image: HTMLElement; _updateZIndex: () => void };

/**
 * An image overlay that shows a canvas, so a frame can be drawn again without encoding a picture.
 * Leaflet's own overlay only takes a URL or an <img>. Everything else, placement, zoom animation
 * and opacity, is Leaflet's own code; only the creation of the element differs.
 */
export default class CanvasOverlay extends L.ImageOverlay {
  private readonly canvas: HTMLCanvasElement;

  constructor(
    canvas: HTMLCanvasElement,
    bounds: L.LatLngBoundsExpression,
    options?: L.ImageOverlayOptions,
  ) {
    super('', bounds, options);
    this.canvas = canvas;
  }

  // Leaflet calls this once, before the element is added to the map.
  protected _initImage(): void {
    const self = this as unknown as WithImage;
    const canvas = this.canvas;
    self._image = canvas;
    canvas.classList.add('leaflet-image-layer');
    if (this._map?.options.zoomAnimation && L.Browser.any3d) {
      canvas.classList.add('leaflet-zoom-animated');
    } else {
      canvas.classList.add('leaflet-zoom-hide');
    }
    if (this.options.className) canvas.classList.add(...this.options.className.split(' '));
    canvas.onselectstart = L.Util.falseFn;
    canvas.onmousemove = L.Util.falseFn;
    canvas.setAttribute('role', 'presentation');
    if (this.options.zIndex) self._updateZIndex();
  }
}
