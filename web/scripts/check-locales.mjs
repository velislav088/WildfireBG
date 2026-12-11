// SPDX-License-Identifier: GPL-3.0-or-later
import { readFileSync } from 'node:fs';

function leaves(value, path = '', result = new Map()) {
  if (value && typeof value === 'object' && !Array.isArray(value) && Object.keys(value).length) {
    for (const [key, child] of Object.entries(value)) {
      leaves(child, path ? `${path}.${key}` : key, result);
    }
  } else {
    if (typeof value !== 'string' || !value.trim()) {
      throw new Error(`Empty or non-string translation: ${path}`);
    }
    result.set(path, value);
  }
  return result;
}

try {
  // common.json is the first screen's text; the other files are a page's or a part's, loaded with it
  // (learn, guide, how and method are the reading pages of T-067, kresna the fourth of T-088; notFound is the page for an
  // unknown address, T-095; time is the basis of a result's times, ADR-0029).
  const load = (language) => {
    const merged = new Map();
    for (const file of [
      'common',
      'home',
      'cluster',
      'history',
      'wind',
      'time',
      'learn',
      'guide',
      'how',
      'method',
      'kresna',
      'notFound',
    ]) {
      const parsed = JSON.parse(
        readFileSync(
          new URL(`../src/i18n/locales/${language}/${file}.json`, import.meta.url),
          'utf8',
        ),
      );
      for (const [key, value] of leaves(parsed)) merged.set(key, value);
    }
    return merged;
  };
  const en = load('en');
  const bg = load('bg');
  const missing = [
    ...[...en.keys()].filter((key) => !bg.has(key)).map((key) => `Missing in bg: ${key}`),
    ...[...bg.keys()].filter((key) => !en.has(key)).map((key) => `Missing in en: ${key}`),
  ];
  if (missing.length) throw new Error(missing.join('\n'));
  console.log(`Locales match: ${en.size} non-empty keys in en and bg.`);
} catch (error) {
  console.error(error.message);
  process.exitCode = 1;
}
