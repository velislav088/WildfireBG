// SPDX-License-Identifier: GPL-3.0-or-later
// Regression tests for the token check (T-057): it must reject every kind of raw value the
// acceptance criterion names, and accept the ways a stylesheet legitimately uses tokens.
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { expect, it } from 'vitest';
import { findProblems } from './check-tokens.mjs';

const messages = (css) => findProblems(css).map(([, message]) => message);

it.each([
  ['a named colour', '.a { color: red; }', 'raw colour'],
  ['a named colour in a shorthand', '.a { border: 1px solid white; }', 'raw colour'],
  ['a hex colour', '.a { background: #fff; }', 'raw colour'],
  ['a short hex colour with alpha', '.a { background: #fff8; }', 'raw colour'],
  ['rgb()', '.a { color: rgb(0 0 0 / 0.5); }', 'raw colour'],
  ['oklch()', '.a { color: oklch(60% 0.1 120); }', 'raw colour'],
  ['a colour in a var() fallback', '.a { color: var(--ink, #000); }', 'raw colour'],
  ['a colour in a shadow', '.a { box-shadow: 0 1px 2px black; }', 'raw colour'],
  ['a raw colour in a custom property', '.a { --mine: #123456; }', 'custom property'],
  ['a raw size in a custom property', '.a { --mine: 12px; }', 'custom property'],
  ['a raw font size', '.a { font-size: 14px; }', 'raw size'],
  ['a font size in rem', '.a { font-size: 1.2rem; }', 'raw size'],
  ['a raw padding', '.a { padding: 3px 0; }', 'raw spacing'],
  ['a padding in vh', '.a { padding: 2vh; }', 'raw spacing'],
  ['a margin in a calc', '.a { margin: calc(var(--space-2) + 3px); }', 'raw spacing'],
  ['a gap in percent', '.a { gap: 5%; }', 'raw spacing'],
  ['a raw radius', '.a { border-radius: 4px; }', 'raw radius'],
  ['a radius in percent', '.a { border-radius: 50%; }', 'raw radius'],
  ['a corner radius', '.a { border-top-left-radius: 2px; }', 'raw radius'],
])('rejects %s', (_, css, expected) => {
  expect(messages(css).join('\n')).toContain(expected);
});

it.each([
  ['tokens', '.a { color: var(--ink); padding: var(--space-2) var(--space-3); }'],
  ['zero', '.a { padding: 0; margin: 0 auto; border-radius: 0; }'],
  ['keywords', '.a { color: transparent; background: currentColor; }'],
  ['an env() inset', '.a { padding-top: max(var(--space-4), env(safe-area-inset-top)); }'],
  ['a calc of tokens', '.a { margin: calc(-1 * var(--space-2)) 0 0; }'],
  ['a layout size', '.a { width: 44px; height: 50%; max-width: 560px; }'],
  ['a border width', '.a { border: 1px solid var(--rule); outline: 3px solid var(--focus); }'],
  ['a timing', '.a { transition: opacity 120ms ease; animation-duration: 1.6s; }'],
  ['a name that contains a colour word', '.a { background: var(--ember-soft); }'],
  ['a class named like a colour', '.red { color: var(--error); }'],
  ['a comment with a hex colour', '/* #fff and red and 12px */ .a { color: var(--ink); }'],
  ['a custom property that uses tokens', '.a { --mine: var(--space-3); }'],
])('accepts %s', (_, css) => {
  expect(messages(css)).toEqual([]);
});

it('reports the line of the offence', () => {
  expect(findProblems('.a {\n  color: var(--ink);\n  padding: 3px;\n}')).toEqual([
    [3, 'padding: raw spacing in "3px"'],
  ]);
});

it('passes on the real stylesheet', () => {
  const here = dirname(fileURLToPath(import.meta.url));
  const css = readFileSync(join(here, '../src/styles.css'), 'utf8');
  expect(findProblems(css)).toEqual([]);
});
