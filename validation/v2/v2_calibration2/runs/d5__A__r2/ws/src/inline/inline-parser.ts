import { InlineNode } from "../types";
import { matchCodeSpan } from "./code-span";
import { matchEmphasis } from "./emphasis";
import { matchLink } from "./links";

export function parseInline(text: string): InlineNode[] {
  const out: InlineNode[] = [];
  let buf = "";
  const flush = () => { if (buf) { out.push({ type: "text", value: buf }); buf = ""; } };
  let i = 0;
  while (i < text.length) {
    const c = text[i];
    let m = null;
    if (c === "\\" && i + 1 < text.length && /[\\`*_\[\]()#!>-]/.test(text[i + 1])) {
      buf += text[i + 1]; i += 2; continue;
    }
    if (c === "`") m = matchCodeSpan(text, i);
    else if (c === "[" || (c === "!" && text[i + 1] === "[")) m = matchLink(text, i, parseInline);
    else if (c === "*" || c === "_") m = matchEmphasis(text, i, parseInline);
    if (m) { flush(); out.push(m.node); i = m.end; }
    else { buf += c; i++; }
  }
  flush();
  return out;
}
