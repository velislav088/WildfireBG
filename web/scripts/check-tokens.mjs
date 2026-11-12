// SPDX-License-Identifier: GPL-3.0-or-later
// Design-token check (T-057). tokens.css is the only place with raw colours and sizes.
// styles.css must use var() for colour, font size, spacing and radius. Layout dimensions
// (width, height, inset), border widths and animation timings are not tokens and are not
// checked. Exit code 1 lists every offence with its line.
import { readFileSync } from 'node:fs';

const file = new URL('../src/styles.css', import.meta.url);
const source = readFileSync(file, 'utf8');

// Properties whose values must come from tokens, and what a raw value looks like.
const SPACING =
  /^(padding|margin|gap|row-gap|column-gap)(-(top|right|bottom|left|inline|block)(-(start|end))?)?$/;
const COLOUR = /#[0-9a-fA-F]{3,8}\b|\b(rgb|rgba|hsl|hsla|hwb|lab|lch|oklab|oklch|color)\(/;
const RAW_LENGTH = /(^|[\s(,*+/-])-?\d*\.?\d+(px|rem|em)\b/;

/** Strips comments but keeps line numbers. */
const stripped = source.replace(/\/\*[\s\S]*?\*\//g, (match) => match.replace(/[^\n]/g, ' '));

const problems = [];
let line = 1;
let text = '';
let textLine = 1;
const flush = (terminator) => {
  if (terminator === ';' || terminator === '}') {
    const colon = text.indexOf(':');
    if (colon > 0 && !text.trim().startsWith('@')) {
      const property = text.slice(0, colon).trim().toLowerCase();
      const value = text.slice(colon + 1).trim();
      const noVars = value.replace(/var\([^)]*\)/g, 'var()');
      if (!property.startsWith('--')) {
        if (COLOUR.test(noVars)) {
          problems.push([textLine, `${property}: raw colour in "${value}"`]);
        } else if (property === 'font-size' && RAW_LENGTH.test(noVars)) {
          problems.push([textLine, `font-size: raw size in "${value}"`]);
        } else if (
          property.startsWith('border') &&
          property.endsWith('radius') &&
          RAW_LENGTH.test(noVars)
        ) {
          problems.push([textLine, `${property}: raw radius in "${value}"`]);
        } else if (SPACING.test(property) && RAW_LENGTH.test(noVars)) {
          problems.push([textLine, `${property}: raw spacing in "${value}"`]);
        }
      }
    }
  }
  text = '';
};

for (const char of stripped) {
  if (char === '\n') line += 1;
  if (char === '{' || char === '}' || char === ';') {
    flush(char);
    textLine = line;
  } else {
    if (!text.trim() && char.trim()) textLine = line;
    text += char;
  }
}

if (problems.length) {
  console.error('styles.css has raw values; use the tokens of src/tokens.css (web/DESIGN.md):');
  for (const [number, message] of problems) console.error(`  styles.css:${number}  ${message}`);
  process.exit(1);
}
console.log('styles.css uses tokens only.');
