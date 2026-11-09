// SPDX-License-Identifier: GPL-3.0-or-later
import { render, screen } from '@testing-library/react';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { describe, expect, it, vi } from 'vitest';
import App from '../App';
import { MockApi } from '../api/mock';
import '../i18n';

vi.mock('../map/MapView', () => ({ default: () => <div /> }));

// The legal text lives in docs/data/ATTRIBUTION.md under "Text for the app footer",
// as a block quote wrapped over several lines. Each entry starts with its label.
function footerTextFromAttributionDoc(): string[] {
  const doc = readFileSync(resolve('../docs/data/ATTRIBUTION.md'), 'utf8');
  const section = doc.split('## Text for the app footer')[1].split('\n## ')[0];
  const quoted = section
    .split(/\r?\n/)
    .filter((line) => line.startsWith('>'))
    .map((line) => line.replace(/^>\s?/, '').trim())
    .join(' ');
  return quoted
    .split(/ (?=Land cover: |Weather context: )/)
    .map((entry) => entry.trim())
    .filter(Boolean);
}

describe('footer attribution', () => {
  it('reads three entries from the attribution document', () => {
    const entries = footerTextFromAttributionDoc();
    expect(entries).toHaveLength(3);
    expect(entries[0]).toMatch(/^Elevation: produced using Copernicus WorldDEM-30/);
    expect(entries[1]).toMatch(/^Land cover: .*CC BY 4\.0\.$/);
  });

  it('renders the exact text from docs/data/ATTRIBUTION.md in the footer', async () => {
    render(<App api={new MockApi()} />);
    await screen.findByRole('button', { name: 'Run simulation' });
    const footer = screen.getByRole('contentinfo');
    const rendered = Array.from(footer.querySelectorAll('p')).map((p) => p.textContent);
    expect(rendered).toEqual(footerTextFromAttributionDoc());
    expect(footer).toHaveTextContent(
      '© DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved.',
    );
    expect(footer).toHaveTextContent('Buchhorn et al., doi:10.5281/zenodo.3939050, CC BY 4.0.');
  });
});
