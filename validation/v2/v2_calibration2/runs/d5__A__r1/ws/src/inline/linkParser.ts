import { InlineNode } from '../types';
import { Match } from './codeSpan';

/** Index of the `]` matching the `[` at `open`, honouring nesting and escapes. */
function findClose(text: string, open: number): number {
  let depth = 0;
  for (let k = open; k < text.length; k++) {
    if (text[k] === '\\') k++;
    else if (text[k] === '[') depth++;
    else if (text[k] === ']' && --depth === 0) return k;
  }
  return -1;
}

/** Matches [label](href) or ![alt](src) at index i. `parse` formats link labels. */
export function tryLink(text: string, i: number, parse: (s: string) => InlineNode[]): Match | null {
  const image = text[i] === '!';
  const open = image ? i + 1 : i;
  if (text[open] !== '[') return null;
  const close = findClose(text, open);
  if (close === -1 || text[close + 1] !== '(') return null;
  let end = -1;
  for (let k = close + 2, depth = 1; k < text.length; k++) { // balanced parens
    if (text[k] === '(') depth++;
    else if (text[k] === ')' && --depth === 0) { end = k; break; }
  }
  if (end === -1) return null;
  const href = text.slice(close + 2, end).trim().split(/\s+/)[0] ?? '';
  const label = text.slice(open + 1, close);
  if (image) return { node: { type: 'image', src: href, alt: label }, end: end + 1 };
  return { node: { type: 'link', href, children: parse(label) }, end: end + 1 };
}
