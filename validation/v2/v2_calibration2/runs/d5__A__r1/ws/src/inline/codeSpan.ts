import { InlineNode } from '../types';

export interface Match { node: InlineNode; end: number }

/** Matches `code` or ``code with ` inside`` starting at index i. */
export function tryCodeSpan(text: string, i: number): Match | null {
  let n = 0;
  while (text[i + n] === '`') n++;
  const fence = '`'.repeat(n);
  let j = i + n;
  while ((j = text.indexOf(fence, j)) !== -1) {
    if (text[j + n] !== '`') {
      const value = text.slice(i + n, j).replace(/\n/g, ' ').replace(/^ (.*[^ ].*) $/, '$1');
      return { node: { type: 'code', value }, end: j + n };
    }
    while (text[j] === '`') j++; // skip longer run
  }
  return null;
}
