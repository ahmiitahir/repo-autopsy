import { InlineNode } from "../types";
import { Match } from "./code-span";

type Parse = (s: string) => InlineNode[];

export function matchEmphasis(text: string, pos: number, parse: Parse): Match | null {
  const ch = text[pos];
  const strong = text[pos + 1] === ch;
  const delim = strong ? ch + ch : ch;
  const from = pos + delim.length;
  if (from >= text.length || /\s/.test(text[from])) return null;
  let close = text.indexOf(delim, from + 1);
  while (close !== -1 && (/\s/.test(text[close - 1]) || (ch === "_" && /\w/.test(text[close + delim.length] ?? "")))) {
    close = text.indexOf(delim, close + 1);
  }
  if (close === -1) return null;
  const children = parse(text.slice(from, close));
  return { node: { type: strong ? "strong" : "em", children }, end: close + delim.length };
}
