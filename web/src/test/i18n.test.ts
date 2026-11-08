// SPDX-License-Identifier: GPL-3.0-or-later
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import ts from 'typescript';
import { expect, it } from 'vitest';

function visibleLiterals(source: string): string[] {
  const tree = ts.createSourceFile(
    'component.tsx',
    source,
    ts.ScriptTarget.Latest,
    true,
    ts.ScriptKind.TSX,
  );
  const literals: string[] = [];
  function visit(node: ts.Node): void {
    if (ts.isJsxText(node) && node.text.trim()) literals.push(node.text.trim());
    if (
      ts.isJsxExpression(node) &&
      node.expression &&
      ts.isStringLiteralLike(node.expression) &&
      (!ts.isJsxAttribute(node.parent) ||
        ['aria-label', 'title', 'placeholder', 'alt'].includes(node.parent.name.getText(tree)))
    ) {
      literals.push(node.expression.text);
    }
    if (
      ts.isJsxAttribute(node) &&
      ['aria-label', 'title', 'placeholder', 'alt'].includes(node.name.getText(tree)) &&
      node.initializer &&
      ts.isStringLiteral(node.initializer)
    )
      literals.push(node.initializer.text);
    ts.forEachChild(node, visit);
  }
  visit(tree);
  return literals;
}

it('rejects visible expression literals as well as raw JSX and accessible attributes', () => {
  expect(
    visibleLiterals(`<div title={'Hidden label'}><p>{'Hidden text'}</p><p>Raw text</p></div>`),
  ).toEqual(['Hidden label', 'Hidden text', 'Raw text']);
});

it.each(['App.tsx', 'map/MapView.tsx', 'map/OverlayControls.tsx'])(
  'keeps visible JSX text and accessible labels translated in %s',
  (path) => {
    expect(visibleLiterals(readFileSync(resolve('src', path), 'utf8'))).toEqual([]);
  },
);
