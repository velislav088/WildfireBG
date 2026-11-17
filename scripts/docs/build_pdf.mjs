// SPDX-License-Identifier: GPL-3.0-or-later
// Builds the Bulgarian competition PDFs from Markdown with headless Chromium (ADR-0020).
//
//   node scripts/docs/build_pdf.mjs brochure    -> dist-docs/brochure-bg.pdf (fails unless exactly 2 pages)
//   node scripts/docs/build_pdf.mjs report      -> dist-docs/<project name>.pdf (fails above 5 pages
//                                                   or when a font other than Times New Roman is embedded)
//
// The report follows Appendix 1 of the regulations: A4, Times New Roman 12 pt, line spacing 1.5. Its
// phone numbers and e-mail addresses are never committed: `{{key}}` placeholders are filled from the
// untracked docs/report/bg/contacts.local.json (shape in contacts.example.json) or from the file named
// by WILDFIRE_DOC_CONTACTS. The project name comes from docs/report/bg/project.json (M-22).
//
// Needs the web/ dependencies and Playwright's Chromium (see docs/report/bg/README.md).
// The converter handles only the Markdown subset the report uses: headings, paragraphs, **bold**,
// *italic*, `code`, fenced code, bullet lists, tables and images.
import { createRequire } from 'node:module';
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '../..');
const require = createRequire(resolve(root, 'web/package.json'));
const { chromium } = require('playwright');

const projectName = JSON.parse(readFileSync(resolve(root, 'docs/report/bg/project.json'), 'utf8')).name;

const TARGETS = {
  report: { input: 'docs/report/bg/report.md', output: `dist-docs/${projectName}.pdf`, maxPages: 5, font: 'TimesNewRoman', print: true },
  // The brochure is hand-written HTML with its own styles; the script adds the font and a base URL.
  brochure: { input: 'docs/brochure/brochure.html', output: 'dist-docs/brochure-bg.pdf', exactPages: 2, html: true },
};

const fontFile = (name) =>
  pathToFileURL(resolve(root, `web/node_modules/@fontsource-variable/ibm-plex-sans/files/${name}`)).href;

const esc = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');

export function inline(text) {
  return esc(text)
    .replace(/`([^`]+)`/g, '<code>$1</code>')
    .replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>')
    .replace(/\*([^*\n]+)\*/g, '<em>$1</em>')
    .replace(/\[([^\]]+)\]\(([^)]+)\)/g, '$1');
}

export function toHtml(markdown, baseDir) {
  const lines = markdown.split(/\r?\n/);
  const out = [];
  let i = 0;
  while (i < lines.length) {
    const line = lines[i];
    if (!line.trim()) { i++; continue; }
    if (line.startsWith('```')) {
      const code = [];
      for (i++; i < lines.length && !lines[i].startsWith('```'); i++) code.push(lines[i]);
      i++;
      out.push(`<pre>${esc(code.join('\n'))}</pre>`);
      continue;
    }
    const heading = /^(#{1,6}) (.*)$/.exec(line);
    if (heading) { out.push(`<h${heading[1].length}>${inline(heading[2])}</h${heading[1].length}>`); i++; continue; }
    const image = /^!\[([^\]]*)\]\(([^)]+)\)\s*$/.exec(line);
    if (image) {
      const src = pathToFileURL(resolve(baseDir, image[2])).href;
      const caption = [];
      for (i++; i < lines.length && !lines[i].trim(); i++);
      while (i < lines.length && lines[i].trim() && /^\*[^*]/.test(lines[i]) || (caption.length && i < lines.length && lines[i].trim())) caption.push(lines[i++]);
      out.push(`<figure><img src="${src}" alt="${esc(image[1])}"><figcaption>${inline(caption.join(' '))}</figcaption></figure>`);
      continue;
    }
    if (line.startsWith('|')) {
      const rows = [];
      for (; i < lines.length && lines[i].startsWith('|'); i++) rows.push(lines[i]);
      const cells = (r) => r.replace(/^\||\|$/g, '').split('|').map((c) => c.trim());
      const [head, , ...body] = rows;
      out.push('<table><thead><tr>' + cells(head).map((c) => `<th>${inline(c)}</th>`).join('') + '</tr></thead><tbody>' +
        body.map((r) => '<tr>' + cells(r).map((c) => `<td>${inline(c)}</td>`).join('') + '</tr>').join('') + '</tbody></table>');
      continue;
    }
    if (/^- /.test(line)) {
      const items = [];
      for (; i < lines.length && lines[i].trim(); i++) {
        if (/^- /.test(lines[i])) items.push(lines[i].slice(2));
        else items[items.length - 1] += ' ' + lines[i].trim();
      }
      out.push('<ul>' + items.map((t) => `<li>${inline(t)}</li>`).join('') + '</ul>');
      continue;
    }
    const para = [];
    for (; i < lines.length && lines[i].trim() && !/^(#|```|\||- |!\[)/.test(lines[i]); i++) para.push(lines[i]);
    // A line no branch consumed would loop for ever: refuse it instead.
    if (!para.length) throw new Error(`unsupported Markdown at line ${i + 1}: ${line}`);
    out.push(`<p>${inline(para.join(' '))}</p>`);
  }
  return out.join('\n');
}

const fontFaces = `
@font-face { font-family: 'Plex'; font-weight: 100 700; src: url('${fontFile('ibm-plex-sans-latin-wght-normal.woff2')}'); unicode-range: U+0000-00FF, U+2000-206F, U+2190-21FF, U+2200-22FF; }
@font-face { font-family: 'Plex'; font-weight: 100 700; src: url('${fontFile('ibm-plex-sans-cyrillic-wght-normal.woff2')}'); unicode-range: U+0301, U+0400-045F, U+0490-0491, U+04B0-04B1, U+2116; }
`;

const css = `${fontFaces}
@page { size: A4; margin: 14mm 15mm; }
body { font-family: 'Plex', sans-serif; font-size: 11pt; line-height: 1.4; color: #14211b; }
h1 { font-size: 16pt; margin: 0 0 3mm; line-height: 1.2; }
h2 { font-size: 12.5pt; margin: 4.5mm 0 1.5mm; break-after: avoid; }
h3, h4, h5, h6 { font-size: 11pt; margin: 3mm 0 1mm; break-after: avoid; }
p { margin: 0 0 2mm; } ul { margin: 0 0 2mm; padding-left: 5mm; } li { margin-bottom: 0.8mm; }
code { font-size: 9.6pt; background: #eef2ef; padding: 0 1mm; border-radius: 1mm; }
pre { font-size: 9.4pt; background: #eef2ef; padding: 1.5mm 2.5mm; margin: 1mm 0 2mm; white-space: pre-wrap; border-radius: 1mm; break-inside: avoid; }
table { border-collapse: collapse; width: 100%; font-size: 9.6pt; margin: 1mm 0 2.5mm; break-inside: avoid; }
th, td { border: 0.3mm solid #7f9187; padding: 0.8mm 1.6mm; text-align: left; } th { background: #e3e9e4; }
figure { margin: 2mm 0 3mm; text-align: center; break-inside: avoid; }
figure img { max-width: 100%; max-height: 80mm; }
figcaption { font-size: 9.2pt; color: #3d4b44; text-align: left; margin-top: 1mm; }
`;

// Print rules of Appendix 1. Everything is Times New Roman 12 pt; headings are bold, not larger.
const printCss = `
@page { size: A4; margin: 20mm; }
body { font-family: 'Times New Roman', serif; font-size: 12pt; line-height: 1.5; color: #000; }
h1, h2, h3, h4, h5, h6 { font-size: 12pt; font-weight: bold; margin: 3mm 0 0; break-after: avoid; }
h1 { text-align: center; margin-top: 0; }
p { margin: 0 0 1.5mm; text-align: justify; } ul { margin: 0 0 1.5mm; padding-left: 6mm; } li { margin: 0; }
code, pre { font-family: 'Times New Roman', serif; font-size: 12pt; }
pre { margin: 0 0 1.5mm 6mm; white-space: pre-wrap; font-style: italic; break-inside: avoid; }
table { border-collapse: collapse; width: 100%; font-size: 12pt; line-height: 1.2; margin: 1mm 0 2mm; break-inside: avoid; }
th, td { border: 0.3mm solid #000; padding: 0.5mm 1.5mm; text-align: left; } th { font-weight: bold; }
figure { margin: 1.5mm 0 2mm; text-align: center; break-inside: avoid; }
figure img { max-width: 100%; max-height: 62mm; }
figcaption { text-align: left; margin-top: 1mm; }
`;

// Fills `{{key}}` from the contacts file; a key it does not hold stays visible as a [TODO] marker.
export function fillContacts(markdown, contacts) {
  return markdown.replace(/\{\{(\w+)\}\}/g, (_, key) =>
    key === 'project_name' ? projectName : (contacts[key] ?? `[TODO: ${key}]`));
}

export function readContacts() {
  const file = process.env.WILDFIRE_DOC_CONTACTS || resolve(root, 'docs/report/bg/contacts.local.json');
  if (!existsSync(file)) {
    console.warn(`no contacts file at ${file}: phone numbers and e-mail addresses stay as [TODO] markers`);
    return {};
  }
  return JSON.parse(readFileSync(file, 'utf8'));
}

// Names of the fonts embedded in a PDF written by Chromium (font dictionaries are not compressed).
export function embeddedFonts(pdfLatin1) {
  return [...new Set([...pdfLatin1.matchAll(/\/BaseFont\s*\/([^\s/<>\[\]()]+)/g)].map((m) => m[1].replace(/^[A-Z]{6}\+/, '')))];
}

export async function build(name) {
  const target = TARGETS[name];
  if (!target) throw new Error(`unknown target "${name}"; use: ${Object.keys(TARGETS).join(', ')}`);
  const source = resolve(root, target.input);
  const raw = readFileSync(source, 'utf8');
  const markdown = target.print ? fillContacts(raw, readContacts()) : raw;
  const todos = (markdown.match(/\[TODO[^\]]*\]/g) ?? []).length;
  const html = target.html
    ? markdown.replace('<head>', `<head><base href="${pathToFileURL(dirname(source)).href}/"><style>${fontFaces}</style>`)
    : `<!doctype html><html lang="bg"><head><meta charset="utf-8"><title>${esc(projectName)}</title><style>${target.print ? printCss : css}</style></head><body>${toHtml(markdown, dirname(source))}</body></html>`;
  const outPath = resolve(root, target.output);
  mkdirSync(dirname(outPath), { recursive: true });
  const htmlPath = outPath.replace(/\.pdf$/, '.html');
  writeFileSync(htmlPath, html);
  const browser = await chromium.launch();
  try {
    const page = await browser.newPage();
    await page.goto(pathToFileURL(htmlPath).href);
    await page.evaluate(() => document.fonts.ready);
    await page.pdf({ path: outPath, format: 'A4', printBackground: true, preferCSSPageSize: true });
  } finally {
    await browser.close();
  }
  const pdf = readFileSync(outPath, 'latin1');
  const pages = (pdf.match(/\/Type\s*\/Page[^s]/g) ?? []).length;
  console.log(`${target.output}: ${pages} page(s), ${todos} open [TODO] marker(s)`);
  if (target.exactPages && pages !== target.exactPages) {
    console.error(`FAIL: ${pages} pages, it must be exactly ${target.exactPages}`);
    process.exitCode = 1;
  }
  if (target.maxPages && pages > target.maxPages) {
    console.error(`FAIL: ${pages} pages, the limit is ${target.maxPages}`);
    process.exitCode = 1;
  }
  if (target.font) {
    const fonts = embeddedFonts(pdf);
    // CI has no Times New Roman. WILDFIRE_ALLOW_METRIC_FONT=1 accepts Liberation Serif, which has the same
    // metrics, so the page count is the same. The build for the submission runs without it.
    const allowed = process.env.WILDFIRE_ALLOW_METRIC_FONT === '1' ? [target.font, 'LiberationSerif'] : [target.font];
    const wrong = fonts.filter((f) => !allowed.some((ok) => f.includes(ok)));
    console.log(`fonts: ${fonts.join(', ') || 'none'}`);
    if (!fonts.length || wrong.length) {
      console.error(`FAIL: every embedded font must be ${target.font}; found ${wrong.join(', ') || 'no font'}`);
      process.exitCode = 1;
    }
  }
  return pages;
}

if (process.argv[1] && pathToFileURL(resolve(process.argv[1])).href === import.meta.url) {
  await build(process.argv[2] ?? 'report');
}
