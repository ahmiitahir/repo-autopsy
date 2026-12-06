import { InlineNode } from '../types';
import { tryCodeSpan } from './codeSpan';
import { tryEmphasis } from './emphasis';
import { tryLink } from './linkParser';

const ESCAPABLE = '\\`*_{}[]()#+-.!>~|';

/** Converts raw inline Markdown into a tree of inline nodes. */
export function parseInline(text: string): InlineNode[] {
  const out: InlineNode[] = [];
  let buf = '';
  const flush = () => { if (buf) { out.push({ type: 'text', value: buf }); buf = ''; } };

  let i = 0;
  while (i < text.length) {
    const ch = text[i];
    if (ch === '\\' && i + 1 < text.length && ESCAPABLE.includes(text[i + 1])) {
      buf += text[i + 1]; i += 2; continue;
    }
    if (ch === '\\' && text[i + 1] === '\n') { flush(); out.push({ type: 'br' }); i += 2; continue; }
    if (ch === ' ' && text.startsWith('  \n', i)) {
      let k = i; while (text[k] === ' ') k++;
      flush(); out.push({ type: 'br' }); i = k + 1; continue;
    }
    const m =
      ch === '`' ? tryCodeSpan(text, i) :
      ch === '[' || ch === '!' ? tryLink(text, i, parseInline) :
      ch === '*' || ch === '_' ? tryEmphasis(text, i, parseInline) : null;
    if (m) { flush(); out.push(m.node); i = m.end; continue; }
    if (ch === '`') { // unmatched backtick run is literal
      let n = 0; while (text[i + n] === '`') n++;
      buf += text.slice(i, i + n); i += n; continue;
    }
    buf += ch; i++;
  }
  flush();
  return out;
}
