import { Block } from "../types";
import { toLines } from "./normalize";
import * as P from "./patterns";

function startsBlock(line: string): boolean {
  return (
    P.HEADING.test(line) || P.FENCE.test(line) || P.HR.test(line) ||
    P.QUOTE.test(line) || P.UL_ITEM.test(line) || P.OL_ITEM.test(line)
  );
}

export function parseBlocks(source: string): Block[] {
  return parseLines(toLines(source));
}

function parseLines(lines: string[]): Block[] {
  const blocks: Block[] = [];
  let i = 0;
  while (i < lines.length) {
    const line = lines[i];
    let m: RegExpMatchArray | null;

    if (P.BLANK.test(line)) { i++; continue; }

    if ((m = line.match(P.FENCE))) {
      const body: string[] = [];
      i++;
      while (i < lines.length && !/^```\s*$/.test(lines[i])) body.push(lines[i++]);
      i++; // closing fence (or EOF)
      blocks.push({ type: "code", lang: m[1], text: body.join("\n") });
      continue;
    }
    if ((m = line.match(P.HEADING))) {
      blocks.push({ type: "heading", level: m[1].length, raw: m[2], inline: [] });
      i++; continue;
    }
    if (P.HR.test(line)) { blocks.push({ type: "hr" }); i++; continue; }

    if (P.QUOTE.test(line)) {
      const inner: string[] = [];
      while (i < lines.length && (m = lines[i].match(P.QUOTE))) { inner.push(m[1]); i++; }
      blocks.push({ type: "quote", children: parseLines(inner) });
      continue;
    }

    const ul = line.match(P.UL_ITEM);
    const ol = line.match(P.OL_ITEM);
    if (ul || ol) {
      const ordered = !!ol;
      const start = ol ? parseInt(ol[1], 10) : 1;
      const items: { raw: string; inline: [] }[] = [];
      while (i < lines.length) {
        const mm = ordered ? lines[i].match(P.OL_ITEM) : lines[i].match(P.UL_ITEM);
        if (!mm) break;
        items.push({ raw: ordered ? mm[2] : mm[1], inline: [] });
        i++;
      }
      blocks.push({ type: "list", ordered, start, items });
      continue;
    }

    const para: string[] = [];
    while (i < lines.length && !P.BLANK.test(lines[i]) && (para.length === 0 || !startsBlock(lines[i]))) {
      para.push(lines[i].trim());
      i++;
    }
    blocks.push({ type: "paragraph", raw: para.join("\n"), inline: [] });
  }
  return blocks;
}
