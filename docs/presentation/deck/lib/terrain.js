// SPDX-License-Identifier: GPL-3.0-or-later
// The one WebGL renderer of the Kresna relief (T-091). It is created once, on first use, from
// elevation.f32, and every slide draws its canvas into its own 2D canvas with drawImage: browsers
// drop WebGL contexts past about sixteen, so the deck never makes one per slide.
//
// The shading is a hillshade with a soft hypsometric tint in the sage scale of the current theme:
// Lambert light from a moving sun, the normal taken from the bilinear elevation at the pixel.
(function (root) {
  'use strict';

  const SIZE = 1024; // output pixels per side for a 512-cell grid: two pixels per cell

  const VERT = `#version 300 es
in vec2 p; out vec2 uv;
void main() { uv = p * 0.5 + 0.5; uv.y = 1.0 - uv.y; gl_Position = vec4(p, 0.0, 1.0); }`;

  const FRAG = `#version 300 es
precision highp float;
uniform highp sampler2D elev;
uniform vec2 grid;        // cols, rows
uniform float cell;       // metres
uniform vec3 light;       // unit vector toward the sun (east, north, up)
uniform float exaggeration;
uniform vec2 range;       // min, max elevation
uniform vec3 low, high, shadow;
in vec2 uv; out vec4 colour;
float e(vec2 c) {
  ivec2 i = clamp(ivec2(c), ivec2(0), ivec2(grid) - 1);
  return texelFetch(elev, i, 0).r;
}
float bilinear(vec2 c) {
  vec2 f = fract(c - 0.5); vec2 b = floor(c - 0.5);
  return mix(mix(e(b), e(b + vec2(1, 0)), f.x), mix(e(b + vec2(0, 1)), e(b + vec2(1, 1)), f.x), f.y);
}
void main() {
  vec2 c = uv * grid;
  float dzdx = (bilinear(c + vec2(1, 0)) - bilinear(c - vec2(1, 0))) / (2.0 * cell) * exaggeration;
  float dzdy = (bilinear(c + vec2(0, 1)) - bilinear(c - vec2(0, 1))) / (2.0 * cell) * exaggeration;
  vec3 n = normalize(vec3(-dzdx, dzdy, 1.0));   // rows grow southward, so north is -y
  float lambert = max(dot(n, light), 0.0);
  float h = clamp((bilinear(c) - range.x) / (range.y - range.x), 0.0, 1.0);
  vec3 base = mix(low, high, pow(h, 0.8));
  vec3 lit = mix(shadow, base, 0.35 + 0.65 * lambert);
  colour = vec4(lit, 1.0);
}`;

  let instance = null;

  function create() {
    const D = root.Deck;
    const meta = D.meta;
    const elevation = D.data['elevation.f32'];
    const canvas = document.createElement('canvas');
    canvas.width = SIZE;
    canvas.height = SIZE;
    const gl = canvas.getContext('webgl2', { preserveDrawingBuffer: true, antialias: false });
    if (!gl) return fallback(canvas, meta, elevation);

    const shader = (type, src) => {
      const s = gl.createShader(type);
      gl.shaderSource(s, src);
      gl.compileShader(s);
      if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s));
      return s;
    };
    const program = gl.createProgram();
    gl.attachShader(program, shader(gl.VERTEX_SHADER, VERT));
    gl.attachShader(program, shader(gl.FRAGMENT_SHADER, FRAG));
    gl.linkProgram(program);
    gl.useProgram(program);

    const buffer = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
    const loc = gl.getAttribLocation(program, 'p');
    gl.enableVertexAttribArray(loc);
    gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);

    const tex = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, tex);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
    gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.R32F, meta.cols, meta.rows, 0, gl.RED, gl.FLOAT, elevation);

    let lo = Infinity;
    let hi = -Infinity;
    for (const v of elevation) {
      if (v < lo) lo = v;
      if (v > hi) hi = v;
    }
    const u = (name) => gl.getUniformLocation(program, name);
    gl.uniform2f(u('grid'), meta.cols, meta.rows);
    gl.uniform1f(u('cell'), meta.cell_size_m);
    gl.uniform2f(u('range'), lo, hi);
    gl.viewport(0, 0, SIZE, SIZE);

    const rgb = (name) => D.lib.raster.cssColor(name).slice(0, 3).map((v) => v / 255);

    function render({ azimuthDeg = 315, altitudeDeg = 40, exaggeration = 1.6 } = {}) {
      const az = (azimuthDeg * Math.PI) / 180;
      const alt = (altitudeDeg * Math.PI) / 180;
      gl.uniform3f(u('light'), Math.sin(az) * Math.cos(alt), Math.cos(az) * Math.cos(alt), Math.sin(alt));
      gl.uniform1f(u('exaggeration'), exaggeration);
      gl.uniform3fv(u('low'), rgb('--deck-terrain-low'));
      gl.uniform3fv(u('high'), rgb('--deck-terrain-high'));
      gl.uniform3fv(u('shadow'), rgb('--deck-terrain-shadow'));
      gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
      return canvas;
    }
    return { canvas, render, size: SIZE, lost: () => gl.isContextLost() };
  }

  // Without WebGL 2 the relief is flat sage; the deck still works.
  function fallback(canvas, meta) {
    const ctx = canvas.getContext('2d');
    return {
      canvas,
      size: SIZE,
      render() {
        const [r, g, b] = root.Deck.lib.raster.cssColor('--deck-terrain-low');
        ctx.fillStyle = `rgb(${r} ${g} ${b})`;
        ctx.fillRect(0, 0, SIZE, SIZE);
        return canvas;
      },
    };
  }

  // Rendered relief, cached per light, exaggeration and theme as 2D canvases. Copying the WebGL
  // picture costs a GPU read-back, so it happens once per key, never once per frame.
  const cache = new Map();
  const CACHE_MAX = 16;
  function bitmap(opts = {}) {
    const o = { azimuthDeg: 315, altitudeDeg: 40, exaggeration: 1.6, ...opts };
    const key = `${root.Deck.theme()}|${o.azimuthDeg.toFixed(1)}|${o.altitudeDeg}|${o.exaggeration}`;
    let c = cache.get(key);
    if (!c) {
      const t = terrain.get();
      t.render(o);
      c = document.createElement('canvas');
      c.width = t.size;
      c.height = t.size;
      c.getContext('2d').drawImage(t.canvas, 0, 0);
      cache.set(key, c);
      if (cache.size > CACHE_MAX) cache.delete(cache.keys().next().value);
    } else {
      cache.delete(key);
      cache.set(key, c);
    }
    return c;
  }

  const terrain = {
    get() {
      // A GPU reset (plugging in a projector can cause one on Windows) loses the context: make a new
      // one. The cached pictures are 2D canvases and survive.
      if (instance && instance.lost && instance.lost()) instance = null;
      if (!instance) instance = create();
      return instance;
    },
    bitmap,
    SIZE,
    STEP_DEG: 15, // the light moves between cached angles this far apart
  };
  root.Deck = root.Deck || {};
  root.Deck.lib = root.Deck.lib || {};
  root.Deck.lib.terrain = terrain;
  if (typeof module !== 'undefined') module.exports = terrain;
})(globalThis);
