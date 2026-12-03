// SPDX-License-Identifier: GPL-3.0-or-later
// Design-token check (T-057). tokens.css is the only place with raw colours and sizes.
// styles.css must use var() for colour, font size, spacing and radius, and may not define a custom
// property that holds a raw colour or size (new tokens belong in tokens.css, with their role in
// web/DESIGN.md). Layout dimensions (width, height, inset), border widths and animation timings
// are not tokens and are not checked. Exit code 1 lists every offence with its line.
//
// What counts as raw:
//   colour   hex, rgb(), hsl(), hwb(), lab(), lch(), oklab(), oklch(), color(), a named colour
//   length   a number with px, rem, em, ex, ch, vh, vw, vmin, vmax, the dynamic and small/large
//            viewport variants, pt, pc, cm, mm, in, or %, in font-size, spacing and radius
//   allowed  0, var(...), env(...), keywords such as auto, and calc/min/max/clamp of those
import { readFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';

const SPACING =
  /^(padding|margin|gap|row-gap|column-gap)(-(top|right|bottom|left|inline|block)(-(start|end))?)?$/;
const COLOUR_FUNCTION = /#[0-9a-fA-F]{3,8}\b|\b(rgb|rgba|hsl|hsla|hwb|lab|lch|oklab|oklch|color)\(/;
const LENGTH =
  /(^|[\s(,*+/-])-?(\d*\.\d+|\d+)(px|rem|em|ex|ch|vh|vw|vmin|vmax|dvh|dvw|svh|svw|lvh|lvw|pt|pc|cm|mm|in|%)(?![\w%])/;

// CSS named colours. `transparent` and `currentcolor` are keywords, not palette choices.
const NAMED_COLOURS = new Set(
  (
    'aliceblue antiquewhite aqua aquamarine azure beige bisque black blanchedalmond blue blueviolet ' +
    'brown burlywood cadetblue chartreuse chocolate coral cornflowerblue cornsilk crimson cyan ' +
    'darkblue darkcyan darkgoldenrod darkgray darkgreen darkgrey darkkhaki darkmagenta ' +
    'darkolivegreen darkorange darkorchid darkred darksalmon darkseagreen darkslateblue ' +
    'darkslategray darkslategrey darkturquoise darkviolet deeppink deepskyblue dimgray dimgrey ' +
    'dodgerblue firebrick floralwhite forestgreen fuchsia gainsboro ghostwhite gold goldenrod gray ' +
    'green greenyellow grey honeydew hotpink indianred indigo ivory khaki lavender lavenderblush ' +
    'lawngreen lemonchiffon lightblue lightcoral lightcyan lightgoldenrodyellow lightgray ' +
    'lightgreen lightgrey lightpink lightsalmon lightseagreen lightskyblue lightslategray ' +
    'lightslategrey lightsteelblue lightyellow lime limegreen linen magenta maroon ' +
    'mediumaquamarine mediumblue mediumorchid mediumpurple mediumseagreen mediumslateblue ' +
    'mediumspringgreen mediumturquoise mediumvioletred midnightblue mintcream mistyrose moccasin ' +
    'navajowhite navy oldlace olive olivedrab orange orangered orchid palegoldenrod palegreen ' +
    'paleturquoise palevioletred papayawhip peachpuff peru pink plum powderblue purple ' +
    'rebeccapurple red rosybrown royalblue saddlebrown salmon sandybrown seagreen seashell sienna ' +
    'silver skyblue slateblue slategray slategrey snow springgreen steelblue tan teal thistle ' +
    'tomato turquoise violet wheat white whitesmoke yellow yellowgreen'
  ).split(' '),
);

/** True when a word of the value is a named colour. Names inside var(--x) are removed first. */
function hasNamedColour(value) {
  return (value.toLowerCase().match(/[a-z]+/g) ?? []).some((word) => NAMED_COLOURS.has(word));
}

/** Replaces var(--name) with var(), so a token's name is never mistaken for a value. A fallback
 *  inside var(--name, fallback) is kept and checked. */
function stripVar(value) {
  return value.replace(/var\(\s*--[\w-]+\s*\)/g, 'var()').replace(/var\(\s*--[\w-]+\s*,/g, 'var(');
}

/** Returns [line, message] for every raw value in a stylesheet's source text. */
export function findProblems(source) {
  // Strip comments but keep line numbers.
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
        const raw = text.slice(colon + 1).trim();
        const value = stripVar(raw);
        if (property.startsWith('--')) {
          if (COLOUR_FUNCTION.test(value) || hasNamedColour(value) || LENGTH.test(value)) {
            problems.push([textLine, `${property}: a custom property with a raw value "${raw}"`]);
          }
        } else if (COLOUR_FUNCTION.test(value) || hasNamedColour(value)) {
          problems.push([textLine, `${property}: raw colour in "${raw}"`]);
        } else if (property === 'font-size' && LENGTH.test(value)) {
          problems.push([textLine, `font-size: raw size in "${raw}"`]);
        } else if (
          property.startsWith('border') &&
          property.endsWith('radius') &&
          LENGTH.test(value)
        ) {
          problems.push([textLine, `${property}: raw radius in "${raw}"`]);
        } else if (SPACING.test(property) && LENGTH.test(value)) {
          problems.push([textLine, `${property}: raw spacing in "${raw}"`]);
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
  return problems;
}

const invoked = process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href;
if (invoked) {
  // styles.css, and the stylesheet of each page that has its own (T-065).
  const files = [
    'styles.css',
    'cluster/cluster.css',
    'history/history.css',
    'map/wind.css',
    'learn/learn.css',
  ];
  let failed = false;
  for (const file of files) {
    const problems = findProblems(readFileSync(new URL(`../src/${file}`, import.meta.url), 'utf8'));
    if (problems.length) {
      failed = true;
      console.error(`${file} has raw values; use the tokens of src/tokens.css (web/DESIGN.md):`);
      for (const [number, message] of problems) console.error(`  ${file}:${number}  ${message}`);
    }
  }
  if (failed) process.exit(1);
  console.log(`${files.join(' and ')} use tokens only.`);
}
