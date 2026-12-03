// SPDX-License-Identifier: GPL-3.0-or-later
import { act, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import App from '../App';
import { MockApi } from '../api/mock';
import i18n from '../i18n';
import { tipOffset, windArrowIcon } from '../map/windArrow';

const arrow = vi.hoisted(() => ({ toward: null as number | null }));
vi.mock('../map/MapView', () => ({
  default: (props: {
    onSelect: (point: { lat: number; lon: number }) => void;
    windToward?: number | null;
  }) => {
    arrow.toward = props.windToward ?? null;
    return (
      <>
        <button onClick={() => props.onSelect({ lat: 42.74, lon: 25.46 })}>test map click</button>
        <button onClick={() => props.onSelect({ lat: 42.75, lon: 25.47 })}>test map move</button>
      </>
    );
  },
}));

type Handler = (url: string, init?: RequestInit) => Promise<unknown>;
function mockFetch(handler: Handler): ReturnType<typeof vi.fn> {
  const mock = vi.fn(handler);
  vi.stubGlobal('fetch', mock);
  return mock;
}
const reading = (speed: number, from: number) => ({
  ok: true,
  json: async () => ({ current: { wind_speed_10m: speed, wind_direction_10m: from } }),
});

async function open(): Promise<void> {
  render(<App api={new MockApi()} />);
  await screen.findByRole('slider', { name: 'Wind direction compass' });
}
const windStatus = (): HTMLElement =>
  document.querySelector('.current-wind [role="status"]') as HTMLElement;
const field = (label: string): HTMLElement => screen.getByLabelText(label);
const fill = (label: string, value: string): void => {
  fireEvent.change(field(label), { target: { value } });
};

afterEach(async () => {
  vi.unstubAllGlobals();
  await act(() => i18n.changeLanguage('en'));
});

describe('wind compass', () => {
  it('is a labelled slider that follows the numeric field', async () => {
    await open();
    const dial = screen.getByRole('slider', { name: 'Wind direction compass' });
    expect(dial).toHaveAttribute('aria-valuenow', '225');
    expect(dial).toHaveAttribute('aria-valuetext', '225°, south-west');
    fill('Wind toward', '90');
    expect(dial).toHaveAttribute('aria-valuetext', '90°, east');
    expect(screen.getByRole('radio', { name: 'east, 90°' })).toBeChecked();
    fill('Wind toward', '');
    expect(dial).toHaveAttribute(
      'aria-valuetext',
      'Use a speed from 0 to 30 m/s and a direction from 0 to 360°.',
    );
    expect(dial).not.toHaveAttribute('aria-valuenow');
  });

  it('changes the field with the keys in 5 degree steps and wraps at north', async () => {
    await open();
    const dial = screen.getByRole('slider', { name: 'Wind direction compass' });
    fill('Wind toward', '358');
    fireEvent.keyDown(dial, { key: 'ArrowRight' });
    expect(field('Wind toward')).toHaveValue(3);
    fireEvent.keyDown(dial, { key: 'ArrowLeft' });
    fireEvent.keyDown(dial, { key: 'ArrowDown' });
    expect(field('Wind toward')).toHaveValue(353);
    fireEvent.keyDown(dial, { key: 'PageUp' });
    expect(field('Wind toward')).toHaveValue(38);
    fireEvent.keyDown(dial, { key: 'Home' });
    expect(field('Wind toward')).toHaveValue(0);
  });

  it('has eight presets in one radio group that set the field', async () => {
    await open();
    const group = screen.getByRole('group', { name: 'Direction presets' });
    expect(group.querySelectorAll('input[type="radio"]')).toHaveLength(8);
    fireEvent.click(screen.getByRole('radio', { name: 'north-west, 315°' }));
    expect(field('Wind toward')).toHaveValue(315);
    fireEvent.click(screen.getByRole('radio', { name: 'north, 0°' }));
    expect(field('Wind toward')).toHaveValue(0);
    fill('Wind toward', '360');
    expect(screen.getByRole('radio', { name: 'north, 0°' })).toBeChecked();
    fill('Wind toward', '100');
    expect(group.querySelector('input:checked')).toBeNull();
  });

  it('states the convention and is labelled in Bulgarian', async () => {
    await open();
    expect(screen.getByText(/in degrees clockwise from north\.$/)).toBeInTheDocument();
    await act(() => i18n.changeLanguage('bg'));
    const dial = screen.getByRole('slider', { name: 'Компас за посоката на вятъра' });
    expect(dial).toHaveAttribute('aria-valuetext', '225°, югозапад');
    expect(screen.getByText(/по часовниковата стрелка от север\.$/)).toBeInTheDocument();
    expect(screen.getByRole('radio', { name: 'изток, 90°' })).toBeInTheDocument();
    expect(
      screen.getByRole('button', { name: 'Използвай сегашния вятър тук' }),
    ).toBeInTheDocument();
  });
});

describe('wind arrow', () => {
  it('is given the direction of the field, and none when it is not valid', async () => {
    await open();
    expect(arrow.toward).toBe(225);
    fill('Wind toward', '90');
    expect(arrow.toward).toBe(90);
    fill('Wind toward', '400');
    expect(arrow.toward).toBeNull();
  });

  it('points the way the wind blows: north up, east right, south down, west left', () => {
    const sign = (value: number): number => (Math.abs(value) < 1e-9 ? 0 : Math.sign(value));
    for (const [degrees, x, y] of [
      [0, 0, -1],
      [90, 1, 0],
      [180, 0, 1],
      [270, -1, 0],
      [45, 1, -1],
    ] as const) {
      const tip = tipOffset(degrees);
      expect([sign(tip.x), sign(tip.y)]).toEqual([x, y]);
    }
  });

  it('is decorative: hidden from screen readers and turned by the direction', () => {
    const icon = windArrowIcon(90);
    expect(icon.options.html).toContain('aria-hidden="true"');
    expect(icon.options.html).toContain('transform="rotate(90)"');
    // No inline style: the Content-Security-Policy allows no style attributes (T-077).
    expect(icon.options.html).not.toContain('style=');
  });
});

describe('use the current wind here', () => {
  const button = (): HTMLElement =>
    screen.getByRole('button', { name: 'Use the current wind here' });

  it('is disabled with a reason until there is an ignition point', async () => {
    await open();
    expect(button()).toBeDisabled();
    expect(button()).toHaveAccessibleDescription('Choose an ignition point first.');
    fireEvent.click(screen.getByText('test map click'));
    expect(button()).toBeEnabled();
  });

  it('fills both fields from the answer, turning from into toward', async () => {
    const mock = mockFetch(async () => reading(7.4, 270));
    await open();
    fireEvent.click(screen.getByText('test map click'));
    fireEvent.click(button());
    await waitFor(() => expect(field('Wind speed')).toHaveValue(7.4));
    expect(field('Wind toward')).toHaveValue(90);
    expect(windStatus()).toHaveTextContent('Filled in: 7.4 m/s toward 90°');
    expect(screen.getByRole('link', { name: 'Open-Meteo.com' })).toHaveAttribute(
      'href',
      'https://open-meteo.com/',
    );
    expect(screen.getByRole('link', { name: 'CC BY 4.0' })).toHaveAttribute(
      'href',
      'https://creativecommons.org/licenses/by/4.0/',
    );
    const url = new URL(mock.mock.calls[0][0] as string);
    expect(url.searchParams.get('latitude')).toBe('42.74');
    // The values are inputs: the user can still change them.
    fill('Wind speed', '9');
    expect(field('Wind speed')).toHaveValue(9);
  });

  it('says so and changes nothing when the service cannot be reached', async () => {
    mockFetch(async () => {
      throw new TypeError('Failed to fetch');
    });
    await open();
    fireEvent.click(screen.getByText('test map click'));
    fireEvent.click(button());
    expect(await screen.findByText(/could not be read/)).toBeInTheDocument();
    expect(field('Wind speed')).toHaveValue(6);
    expect(field('Wind toward')).toHaveValue(225);
  });

  it('rejects out-of-range numbers and clamps a speed above the limit', async () => {
    mockFetch(async () => reading(4, 400));
    await open();
    fireEvent.click(screen.getByText('test map click'));
    fireEvent.click(button());
    expect(await screen.findByText(/outside the allowed range/)).toBeInTheDocument();
    expect(field('Wind toward')).toHaveValue(225);
    mockFetch(async () => reading(44, 0));
    fireEvent.click(button());
    expect(await screen.findByText(/was set to 30/)).toBeInTheDocument();
    expect(field('Wind speed')).toHaveValue(30);
    expect(field('Wind toward')).toHaveValue(180);
  });

  it('ignores a late answer after the ignition moved', async () => {
    const resolvers: Array<(value: unknown) => void> = [];
    mockFetch(
      (_url, init) =>
        new Promise((resolve) => {
          resolvers.push(resolve);
          init?.signal?.addEventListener('abort', () => resolve(undefined));
        }),
    );
    await open();
    fireEvent.click(screen.getByText('test map click'));
    fireEvent.click(button());
    await waitFor(() => expect(button()).toBeDisabled());
    fireEvent.click(screen.getByText('test map move'));
    await act(async () => {
      resolvers[0](reading(12, 0));
    });
    expect(field('Wind speed')).toHaveValue(6);
    expect(field('Wind toward')).toHaveValue(225);
    expect(windStatus()).toBeEmptyDOMElement();
    expect(button()).toBeEnabled();
  });

  it('drops the lookup when a run starts, so a late answer changes nothing', async () => {
    let signal: AbortSignal | undefined;
    let answer: (value: unknown) => void = () => {};
    mockFetch(
      (_url, init) =>
        new Promise((resolve) => {
          signal = init?.signal ?? undefined;
          answer = resolve;
        }),
    );
    await open();
    fireEvent.click(screen.getByText('test map click'));
    fireEvent.click(button());
    await waitFor(() => expect(signal).toBeDefined());
    fireEvent.click(screen.getByRole('button', { name: 'Run simulation' }));
    // The run uses the wind of the fields as they are, and the lookup is cancelled at once.
    await waitFor(() => expect(signal?.aborted).toBe(true));
    expect(button()).toBeDisabled();
    await act(async () => {
      answer(reading(7.4, 270));
    });
    expect(field('Wind speed')).toHaveValue(6);
    expect(field('Wind toward')).toHaveValue(225);
    expect(arrow.toward).toBe(225);
    expect(windStatus()).toBeEmptyDOMElement();
  });
});
