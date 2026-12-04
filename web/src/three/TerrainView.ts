// SPDX-License-Identifier: GPL-3.0-or-later
// The 3D relief (T-088): the landscape as a lit diorama, with the composite texture of compose.ts
// draped over it, an ember marker on the ignition point and a wind arrow. It is the only module that
// imports three.js, and it is loaded with import() after the page's first paint (src/three/Terrain.tsx),
// so three.js never counts in a page's first screen (npm run check:budget).
import {
  AmbientLight,
  BufferGeometry,
  CanvasTexture,
  Color,
  ConeGeometry,
  CylinderGeometry,
  DirectionalLight,
  DoubleSide,
  Float32BufferAttribute,
  Fog,
  Group,
  HemisphereLight,
  Mesh,
  MeshBasicMaterial,
  MeshLambertMaterial,
  PerspectiveCamera,
  PlaneGeometry,
  Raycaster,
  RingGeometry,
  Scene,
  SphereGeometry,
  SRGBColorSpace,
  Vector2,
  Vector3,
  WebGLRenderer,
} from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import type { Composer } from './compose';
import type { Land } from './land';

const EXAGGERATION = 1.6;
const FLOOR = -14;

export interface ViewOptions {
  /**
   * Turn slowly and pulse the ignition while true (the home replay is playing), until the visitor
   * moves the camera; never under reduced motion. Off, the relief only moves when it is dragged.
   */
  motion?: boolean;
  /** Let the wheel and a pinch zoom the relief (the map page, which has no page to scroll). */
  zoom?: boolean;
  onPick?: (cell: { row: number; col: number }) => void;
}

export default class TerrainView {
  private readonly renderer: WebGLRenderer;
  private readonly scene = new Scene();
  private readonly camera = new PerspectiveCamera(32, 1, 5, 6000);
  private readonly controls: OrbitControls;
  private readonly texture: CanvasTexture;
  private readonly side = new MeshLambertMaterial({ side: DoubleSide });
  private readonly hemi = new HemisphereLight(0xffffff, 0x445544, 0.6);
  private readonly marker = new Group();
  private readonly ring: Mesh<RingGeometry, MeshBasicMaterial>;
  private readonly emberMaterial = new MeshBasicMaterial();
  private readonly arrowMaterial = new MeshLambertMaterial();
  private readonly arrow = new Group();
  private readonly mesh: Mesh;
  private readonly resizeObserver: ResizeObserver;
  private readonly visibility: IntersectionObserver;
  private readonly reduced = window.matchMedia('(prefers-reduced-motion: reduce)');
  private frame = 0;
  private dirty = true;
  private visible = true;
  private moved = false;
  private motion: boolean;

  constructor(
    private readonly host: HTMLElement,
    private readonly land: Land,
    private readonly composer: Composer,
    private readonly options: ViewOptions = {},
  ) {
    const { rows, cols } = land;
    this.motion = Boolean(options.motion);
    this.renderer = new WebGLRenderer({ antialias: true });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    this.renderer.outputColorSpace = SRGBColorSpace;
    this.renderer.domElement.className = 'terrain-canvas';
    host.appendChild(this.renderer.domElement);

    const geometry = new PlaneGeometry(cols, rows, cols - 1, rows - 1);
    geometry.rotateX(-Math.PI / 2);
    const position = geometry.attributes.position!;
    for (let i = 0; i < position.count; i++) {
      const col = ((position.getX(i) + cols / 2) / cols) * (cols - 1);
      const row = ((position.getZ(i) + rows / 2) / rows) * (rows - 1);
      position.setY(i, this.heightAt(row, col));
    }
    geometry.computeVertexNormals();
    this.texture = new CanvasTexture(composer.canvas);
    this.texture.colorSpace = SRGBColorSpace;
    this.texture.anisotropy = this.renderer.capabilities.getMaxAnisotropy();
    this.mesh = new Mesh(geometry, new MeshLambertMaterial({ map: this.texture }));
    this.scene.add(this.mesh);
    this.addSides();

    this.scene.add(this.hemi);
    const sun = new DirectionalLight(0xffffff, 1.6);
    sun.position.set(-300, 420, -300);
    this.scene.add(sun, new AmbientLight(0xffffff, 0.35));
    this.scene.fog = new Fog(0xffffff, 700, 2000);

    // The ignition: a stem, a head and a ring that pulses outward.
    const stem = new Mesh(new CylinderGeometry(0.5, 0.5, 22, 8), this.emberMaterial);
    stem.position.y = 11;
    const head = new Mesh(new SphereGeometry(3, 20, 14), this.emberMaterial);
    head.position.y = 24;
    this.ring = new Mesh(
      new RingGeometry(4, 5.6, 40),
      new MeshBasicMaterial({
        transparent: true,
        opacity: 0.7,
        side: DoubleSide,
        depthWrite: false,
      }),
    );
    this.ring.rotation.x = -Math.PI / 2;
    this.ring.position.y = 0.8;
    this.marker.add(stem, head, this.ring);
    this.marker.position.copy(this.world(land.meta.ignition.row, land.meta.ignition.col));
    this.scene.add(this.marker);
    this.addWind();

    this.controls = new OrbitControls(this.camera, this.renderer.domElement);
    this.controls.enableDamping = true;
    this.controls.dampingFactor = 0.08;
    this.controls.maxPolarAngle = 1.3;
    this.controls.minDistance = 120;
    this.controls.maxDistance = 900;
    this.controls.enablePan = false;
    // On a reading page the wheel scrolls the page, never the relief; only the map page zooms.
    this.controls.enableZoom = Boolean(options.zoom);
    this.controls.autoRotateSpeed = 0.35;
    // OrbitControls sets touch-action: none, which traps a phone's scroll and pinch zoom on the
    // relief. A vertical swipe scrolls and a pinch zooms the page; a sideways drag turns the relief.
    this.renderer.domElement.style.touchAction = 'pan-y pinch-zoom';
    this.controls.addEventListener('start', () => {
      this.moved = true;
    });
    this.controls.addEventListener('change', () => {
      this.dirty = true;
    });
    this.camera.position.set(200, 300, 400);
    this.controls.target.set(0, 10, 0);
    this.controls.update();

    this.retheme();
    this.bindPick();
    this.resizeObserver = new ResizeObserver(() => this.resize());
    this.resizeObserver.observe(host);
    this.visibility = new IntersectionObserver((entries) => {
      this.visible = entries[0]?.isIntersecting ?? true;
    });
    this.visibility.observe(host);
    this.resize();
    this.frame = requestAnimationFrame(this.loop);
  }

  private heightAt(row: number, col: number): number {
    const { rows, cols, elevation, meta } = this.land;
    const r = Math.max(0, Math.min(rows - 1, Math.round(row)));
    const c = Math.max(0, Math.min(cols - 1, Math.round(col)));
    return ((elevation[r * cols + c]! - meta.elevation.min) / meta.cell_size_m) * EXAGGERATION;
  }

  private world(row: number, col: number, lift = 0): Vector3 {
    return new Vector3(
      col - this.land.cols / 2,
      this.heightAt(row, col) + lift,
      row - this.land.rows / 2,
    );
  }

  /** The diorama's four sides and floor, below the lowest point. */
  private addSides(): void {
    const { rows, cols } = this.land;
    const step = 4;
    const edges: Vector3[][] = [[], [], [], []];
    for (let k = 0; k <= cols; k += step) {
      const c = Math.min(k, cols - 1);
      edges[0]!.push(new Vector3(Math.min(k, cols) - cols / 2, this.heightAt(0, c), -rows / 2));
      edges[1]!.push(
        new Vector3(Math.min(k, cols) - cols / 2, this.heightAt(rows - 1, c), rows / 2),
      );
    }
    for (let k = 0; k <= rows; k += step) {
      const r = Math.min(k, rows - 1);
      edges[2]!.push(new Vector3(-cols / 2, this.heightAt(r, 0), Math.min(k, rows) - rows / 2));
      edges[3]!.push(
        new Vector3(cols / 2, this.heightAt(r, cols - 1), Math.min(k, rows) - rows / 2),
      );
    }
    for (const points of edges) {
      const v: number[] = [];
      for (let i = 0; i < points.length - 1; i++) {
        const a = points[i]!;
        const b = points[i + 1]!;
        v.push(
          a.x,
          a.y,
          a.z,
          b.x,
          b.y,
          b.z,
          a.x,
          FLOOR,
          a.z,
          b.x,
          b.y,
          b.z,
          b.x,
          FLOOR,
          b.z,
          a.x,
          FLOOR,
          a.z,
        );
      }
      const g = new BufferGeometry();
      g.setAttribute('position', new Float32BufferAttribute(v, 3));
      g.computeVertexNormals();
      this.scene.add(new Mesh(g, this.side));
    }
    const floor = new Mesh(new PlaneGeometry(cols, rows).rotateX(Math.PI / 2), this.side);
    floor.position.y = FLOOR;
    this.scene.add(floor);
  }

  /** The wind as an arrow floating over the north-west corner, pointing where the wind blows. */
  private addWind(): void {
    const shaft = new Mesh(new CylinderGeometry(1.2, 1.2, 36, 12), this.arrowMaterial);
    shaft.rotation.x = Math.PI / 2;
    const tip = new Mesh(new ConeGeometry(4.4, 12, 16), this.arrowMaterial);
    tip.rotation.x = -Math.PI / 2;
    tip.position.z = -24;
    this.arrow.add(shaft, tip);
    const { rows, cols } = this.land;
    this.arrow.position.copy(this.world(rows * 0.1, cols * 0.1, 40));
    this.scene.add(this.arrow);
    const { speed_ms, toward_deg } = this.land.meta.wind;
    this.setWind(speed_ms, toward_deg);
  }

  /** Points the arrow where the wind blows; hides it in calm air or when the wind is not valid. */
  setWind(speed: number | null, toward: number | null): void {
    this.arrow.visible = speed !== null && toward !== null && speed > 0;
    // Toward 0 degrees is north, which is -z here; the angle turns clockwise seen from above.
    if (toward !== null) this.arrow.rotation.y = -(toward * Math.PI) / 180;
    this.dirty = true;
  }

  /** Moves the ignition marker to a cell of the baked grid, or hides it. */
  setIgnition(cell: { row: number; col: number } | null): void {
    this.marker.visible = cell !== null;
    if (cell) this.marker.position.copy(this.world(cell.row, cell.col));
    this.dirty = true;
  }

  private bindPick(): void {
    const pick = this.options.onPick;
    if (!pick) return;
    const element = this.renderer.domElement;
    let down: { x: number; y: number } | null = null;
    const raycaster = new Raycaster();
    element.addEventListener('pointerdown', (e) => {
      down = { x: e.clientX, y: e.clientY };
    });
    element.addEventListener('pointerup', (e) => {
      if (!down || Math.hypot(e.clientX - down.x, e.clientY - down.y) > 6) return;
      down = null;
      const rect = element.getBoundingClientRect();
      raycaster.setFromCamera(
        new Vector2(
          ((e.clientX - rect.left) / rect.width) * 2 - 1,
          -((e.clientY - rect.top) / rect.height) * 2 + 1,
        ),
        this.camera,
      );
      const hit = raycaster.intersectObject(this.mesh)[0];
      if (!hit?.uv) return;
      pick({
        row: Math.min(this.land.rows - 1, Math.max(0, Math.floor((1 - hit.uv.y) * this.land.rows))),
        col: Math.min(this.land.cols - 1, Math.max(0, Math.floor(hit.uv.x * this.land.cols))),
      });
    });
  }

  /** The composite changed: upload it again. */
  refresh(): void {
    this.texture.needsUpdate = true;
    this.dirty = true;
  }

  retheme(): void {
    const { palette } = this.composer;
    const paper = new Color(palette.paper);
    this.renderer.setClearColor(paper, 1);
    (this.scene.fog as Fog).color.copy(paper);
    this.side.color.set(palette.side);
    this.emberMaterial.color.set(palette.ember);
    this.ring.material.color.set(palette.ember);
    this.arrowMaterial.color.set(palette.ink);
    this.hemi.groundColor.set(palette.dark ? 0x222a26 : 0x8a948e);
    this.refresh();
  }

  private resize(): void {
    const w = this.host.clientWidth;
    const h = this.host.clientHeight;
    if (!w || !h) return;
    this.renderer.setSize(w, h, false);
    this.camera.aspect = w / h;
    this.camera.updateProjectionMatrix();
    this.dirty = true;
  }

  private readonly loop = (t: number): void => {
    this.frame = requestAnimationFrame(this.loop);
    if (!this.visible || document.visibilityState !== 'visible') return;
    const still = this.reduced.matches;
    const moving = this.motion && !still;
    this.controls.autoRotate = moving && !this.moved;
    let busy = this.controls.update() || this.controls.autoRotate;
    if (moving) {
      const k = (t / 1600) % 1;
      this.ring.scale.setScalar(1 + k * 2.2);
      this.ring.material.opacity = 0.7 * (1 - k);
      busy = true;
    } else if (this.ring.scale.x !== 1) {
      // Stopped: the ring rests at its first frame.
      this.ring.scale.setScalar(1);
      this.ring.material.opacity = 0.7;
      busy = true;
    }
    if (busy || this.dirty) {
      this.renderer.render(this.scene, this.camera);
      this.dirty = false;
    }
  };

  /** Starts or stops the turning and the pulse (the replay's play and pause). */
  setMotion(on: boolean): void {
    this.motion = on;
    this.dirty = true;
  }

  dispose(): void {
    cancelAnimationFrame(this.frame);
    this.resizeObserver.disconnect();
    this.visibility.disconnect();
    this.controls.dispose();
    this.scene.traverse((object) => {
      if (object instanceof Mesh) {
        object.geometry.dispose();
        const material = object.material as MeshBasicMaterial | MeshBasicMaterial[];
        (Array.isArray(material) ? material : [material]).forEach((m) => m.dispose());
      }
    });
    this.texture.dispose();
    this.renderer.dispose();
    this.renderer.domElement.remove();
  }
}
