// SPDX-License-Identifier: GPL-3.0-or-later
// What Terrain does when its `land` changes: the old picture goes, and the new bake is painted.
import { useState } from 'react';
import { flushSync } from 'react-dom';
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import { act, render, screen } from '@testing-library/react';
import Terrain from '../three/Terrain';
import type { Land } from '../three/land';

const fake = vi.hoisted(() => ({
  webgl: false,
  /** Loads answer at once, as a bake already in the page's cache does. */
  cached: false,
  drawn: [] as string[],
  loads: new Map<string, () => void>(),
  views: [] as string[],
  /** Runs while a 3D view is being built. */
  building: null as null | (() => void),
}));
vi.mock('../three/land', () => ({
  canUse3d: () => fake.webgl,
  loadLand: (name: string) =>
    fake.cached
      ? Promise.resolve({ name } as unknown as Land)
      : new Promise((done) => fake.loads.set(name, () => done({ name } as unknown as Land))),
}));
vi.mock('../three/compose', () => ({
  Composer: class {
    canvas = { width: 1, height: 1 };
    shown = 1;
    constructor(private land: { name: string }) {}
    draw(): void {
      fake.drawn.push(this.land.name);
    }
    retheme(): void {}
  },
}));
vi.mock('../three/TerrainView', () => ({
  default: class {
    constructor(_host: HTMLElement, land: { name: string }) {
      fake.views.push(land.name);
      fake.building?.();
    }
    refresh(): void {}
    setMotion(): void {}
    retheme(): void {}
    dispose(): void {}
  },
}));

beforeEach(() => {
  Object.assign(fake, { webgl: false, cached: false, drawn: [], views: [], building: null });
  fake.loads.clear();
  vi.stubGlobal(
    'ResizeObserver',
    class {
      observe(): void {}
      disconnect(): void {}
    },
  );
  vi.spyOn(window, 'matchMedia').mockReturnValue({
    addEventListener: () => {},
    removeEventListener: () => {},
  } as unknown as MediaQueryList);
});
afterEach(() => {
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

const layers = { step: 1, scar: false, ignition: true };
const picture = (): HTMLElement => screen.getByRole('img', { name: 'relief' });
const arrive = async (name: string): Promise<void> => {
  await vi.waitFor(() => expect(fake.loads.has(name)).toBe(true));
  await act(async () => {
    fake.loads.get(name)!();
    await new Promise((done) => setTimeout(done, 20));
  });
};

it.each([
  ['flat', false],
  ['3d', true],
])('replaces one %s relief with another and paints the new one', async (mode, webgl) => {
  fake.webgl = webgl;
  const { rerender } = render(<Terrain layers={layers} land="one" label="relief" />);
  await arrive('one');
  expect(picture()).toHaveAttribute('data-mode', mode);
  expect(fake.drawn.at(-1)).toBe('one');

  rerender(<Terrain layers={layers} land="two" label="relief" />);
  expect(picture()).toHaveAttribute('data-mode', 'loading');
  await arrive('two');
  expect(picture()).toHaveAttribute('data-mode', mode);
  expect(fake.drawn.at(-1)).toBe('two');
});

it('paints a bake that is already loaded, when React batches the change', async () => {
  // Nothing waits here, so "loading" and "flat" arrive in one update and the mode never changes.
  fake.cached = true;
  vi.stubGlobal('requestIdleCallback', (run: () => void) => run());
  const ready = vi.fn();
  let swap: (land: string) => void = () => {};
  function Page(): JSX.Element {
    const [land, setLand] = useState('one');
    swap = setLand;
    return <Terrain layers={layers} land={land} label="relief" onReady={ready} />;
  }
  render(<Page />);
  await act(async () => {});
  expect(fake.drawn.at(-1)).toBe('one');

  // act() would flush "loading" on its own; the browser does not, so this step runs without it.
  const env = globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean };
  env.IS_REACT_ACT_ENVIRONMENT = false;
  try {
    flushSync(() => swap('two')); // a synchronous update, as from a click
    await new Promise((done) => setTimeout(done, 50));
  } finally {
    env.IS_REACT_ACT_ENVIRONMENT = true;
  }
  expect(ready).toHaveBeenCalledTimes(2);
  expect(fake.drawn.at(-1)).toBe('two');
});

it('does not report a relief that was replaced while its 3D view failed', async () => {
  fake.webgl = true;
  const ready = vi.fn();
  const { unmount } = render(<Terrain layers={layers} land="one" label="relief" onReady={ready} />);
  fake.building = () => {
    unmount();
    throw new Error('no context');
  };
  await arrive('one');
  expect(fake.views).toEqual(['one']);
  expect(ready).not.toHaveBeenCalled();
});
