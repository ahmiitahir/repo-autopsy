import { InlineNode } from "../types";
import { Match } from "./code-span";

type Parse = (s: string) => InlineNode[];

/** Matches [label](href) or ![alt](src) starting at pos. */
export function matchLink(text: string, pos: number, parse: Parse): Match | null {
  const image = text[pos] === "!";
  const open = image ? pos + 1 : pos;
  const mid = text.indexOf("](", open);
  if (mid === -1) return null;
  const label = text.slice(open + 1, mid);
  if (label.includes("[")) return null;
  const end = text.indexOf(")", mid + 2);
  if (end === -1) return null;
  const href = text.slice(mid + 2, end).trim();
  if (image) return { node: { type: "image", src: href, alt: label }, end: end + 1 };
  return { node: { type: "link", href, children: parse(label) }, end: end + 1 };
}
