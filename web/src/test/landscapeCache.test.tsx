// SPDX-License-Identifier: GPL-3.0-or-later
// Stale-while-revalidate for landscape metadata.
import { render, screen, waitFor } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import App from '../App';
import { readLandscapes, writeLandscapes } from '../api/landscapeCache';
import { MockApi } from '../api/mock';
import type { Landscape } from '../api/types';
import '../i18n';

vi.mock('../map/MapView', () => ({ default: () => <div /> }));

const synthetic: Landscape = {
  id: 'synthetic-01',
  name: 'synthetic-01',
  rows: 64,
  cols: 64,
  cell_size_m: 30,
  origin: { lat: 41.98, lon: 24.6 },
};
const kresna: Landscape = { ...synthetic, id: 'kresna', name: 'Kresna Gorge' };
const DAY = 24 * 60 * 60 * 1000;

describe('landscape cache', () => {
  it('returns what was written while it is fresh', () => {
    writeLandscapes('live', [synthetic], 1000);
    expect(readLandscapes('live', 1000 + DAY)).toEqual([synthetic]);
    expect(readLandscapes('demo', 1000)).toBeNull();
  });

  it('ignores an entry older than a week, or one that does not parse', () => {
    writeLandscapes('live', [synthetic], 0);
    expect(readLandscapes('live', 8 * DAY)).toBeNull();
    localStorage.setItem('wildfirebg.landscapes.v1:live', '{"at":1,"items":[{"id":3}]}');
    expect(readLandscapes('live', 2)).toBeNull();
    localStorage.setItem('wildfirebg.landscapes.v1:live', 'not json');
    expect(readLandscapes('live', 2)).toBeNull();
  });

  it('survives blocked storage', () => {
    const get = vi.spyOn(Storage.prototype, 'getItem').mockImplementation(() => {
      throw new Error('blocked');
    });
    const set = vi.spyOn(Storage.prototype, 'setItem').mockImplementation(() => {
      throw new Error('blocked');
    });
    expect(() => writeLandscapes('live', [synthetic])).not.toThrow();
    expect(readLandscapes('live')).toBeNull();
    get.mockRestore();
    set.mockRestore();
  });

  it('shows the cached list at once, then the fresh list replaces it', async () => {
    writeLandscapes('demo', [synthetic]);
    const api = new MockApi();
    let resolve: (items: Landscape[]) => void = () => undefined;
    vi.spyOn(api, 'landscapes').mockReturnValue(new Promise((done) => (resolve = done)));
    render(<App api={api} mock />);
    // Before the API answers, the cached landscape is already selectable.
    expect(screen.getByLabelText('Landscape')).toHaveValue('synthetic-01');
    expect(screen.queryByRole('option', { name: 'Kresna Gorge' })).toBeNull();
    resolve([synthetic, kresna]);
    expect(await screen.findByRole('option', { name: 'Kresna Gorge' })).toBeInTheDocument();
    expect(screen.getByLabelText('Landscape')).toHaveValue('synthetic-01');
    await waitFor(() => expect(readLandscapes('demo')).toEqual([synthetic, kresna]));
  });

  it('shows a loading skeleton, not an empty list, on a first visit', () => {
    const api = new MockApi();
    vi.spyOn(api, 'landscapes').mockReturnValue(new Promise(() => undefined));
    render(<App api={api} mock />);
    expect(screen.queryByLabelText('Landscape')).toBeNull();
    expect(screen.getByText('Loading landscapes…')).toBeInTheDocument();
  });
});
