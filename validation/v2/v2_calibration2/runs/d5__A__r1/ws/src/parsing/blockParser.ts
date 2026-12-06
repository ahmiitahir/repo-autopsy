import { ListItem, RawBlock } from '../types';
import { FENCE, HEADING, HR, LIST_ITEM, QUOTE } from './patterns';
import { isBlank, readLines } from './lineReader';

export function parseBlocks(source: string): RawBlock[] {
  return parseLines(readLines(source));
}

function startsBlock(line: string): boolean {
  return FENCE.test(line) || HEADING.test(line) || HR.test(line) || QUOTE.test(line) || LIST_ITEM.test(line);
}

function parseLines(lines: string[]): RawBlock[] {
  const blocks: RawBlock[] = [];
  let i = 0;
  while (i < lines.length) {
    const line = lines[i];
    if (isBlank(line)) { i++; continue; }

    let m = FENCE.exec(line);
    if (m) {
      const body: string[] = [];
      i++;
      while (i < lines.length && !(lines[i].trim().startsWith(m[1]) && lines[i].trim() === m[1])) body.push(lines[i++]);
      i++; // skip closing fence (or run off the end)
      blocks.push({ type: 'code', lang: m[2], value: body.join('\n') });
      continue;
    }

    m = HEADING.exec(line);
    if (m) {
      blocks.push({ type: 'heading', level: m[1].length, content: m[2] });
      i++;
      continue;
    }

    if (HR.test(line)) { blocks.push({ type: 'hr' }); i++; continue; }

    if (QUOTE.test(line)) {
      const inner: string[] = [];
      while (i < lines.length && !isBlank(lines[i])) {
        const q = QUOTE.exec(lines[i]);
        if (!q && startsBlock(lines[i])) break;
        inner.push(q ? q[1] : lines[i]); // lazy continuation
        i++;
      }
      blocks.push({ type: 'blockquote', children: parseLines(inner) });
      continue;
    }

    const li = LIST_ITEM.exec(line);
    if (li) {
      const [list, next] = parseList(lines, i);
      blocks.push(list);
      i = next;
      continue;
    }

    const para: string[] = [];
    while (i < lines.length && !isBlank(lines[i]) && (para.length === 0 || !startsBlock(lines[i]))) {
      para.push(lines[i].trim());
      i++;
    }
    blocks.push({ type: 'paragraph', content: para.join('\n') });
  }
  return blocks;
}

function parseList(lines: string[], from: number): [RawBlock, number] {
  const first = LIST_ITEM.exec(lines[from])!;
  const baseIndent = first[1].length;
  const ordered = /\d/.test(first[2]);
  const start = ordered ? parseInt(first[2], 10) : 1;
  const items: ListItem<string>[] = [];
  let i = from;

  while (i < lines.length) {
    const m = LIST_ITEM.exec(lines[i]);
    if (!m || m[1].length !== baseIndent || /\d/.test(m[2]) !== ordered) break;
    const text: string[] = [m[3]];
    const nested: string[] = [];
    i++;
    while (i < lines.length && !isBlank(lines[i])) {
      const next = LIST_ITEM.exec(lines[i]);
      const indent = lines[i].length - lines[i].trimStart().length;
      if (indent > baseIndent) {
        nested.push(lines[i].slice(Math.min(indent, baseIndent + 2)));
      } else if (next || startsBlock(lines[i])) {
        break;
      } else if (nested.length === 0) {
        text.push(lines[i].trim()); // lazy paragraph continuation
      } else break;
      i++;
    }
    items.push({ content: text.join('\n'), children: parseLines(nested) });
    // a single blank line between items keeps the list going
    if (i < lines.length && isBlank(lines[i]) && i + 1 < lines.length) {
      const peek = LIST_ITEM.exec(lines[i + 1]);
      if (peek && peek[1].length === baseIndent && /\d/.test(peek[2]) === ordered) i++;
    }
  }
  return [{ type: 'list', ordered, start, items }, i];
}
