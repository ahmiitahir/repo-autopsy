import { InlineNode } from '../types';
import { Match } from './codeSpan';

/** Matches **strong**, __strong__, *em* or _em_ at index i. */
export function tryEmphasis(text: string, i: number, parse: (s: string) => InlineNode[]): Match | null {
  const ch = text[i];
  if (ch !== '*' && ch !== '_') return null;
  if (ch === '_' && i > 0 && /\w/.test(text[i - 1])) return null; // snake_case stays literal

  const len = text[i + 1] === ch ? 2 : 1;
  const delim = ch.repeat(len);
  const from = i + len;
  if (from >= text.length || /\s/.test(text[from])) return null;

  let j = from;
  while ((j = text.indexOf(delim, j)) !== -1) {
    const afterOk = ch === '*' || !/\w/.test(text[j + len] ?? ' ');
    const notRun = len === 2 || text[j + 1] !== ch;
    if (j > from && !/\s/.test(text[j - 1]) && afterOk && notRun) {
      const children = parse(text.slice(from, j));
      return { node: { type: len === 2 ? 'strong' : 'em', children }, end: j + len };
    }
    j += len;
  }
  return null;
}
