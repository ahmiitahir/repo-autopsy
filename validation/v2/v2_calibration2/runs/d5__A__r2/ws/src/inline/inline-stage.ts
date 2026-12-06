import { Block } from "../types";
import { parseInline } from "./inline-parser";

/** Stage 2: fill in inline nodes (emphasis, code, links, images). */
export function inlineStage(blocks: Block[]): Block[] {
  return blocks.map((b): Block => {
    switch (b.type) {
      case "heading":
      case "paragraph":
        return { ...b, inline: parseInline(b.raw) };
      case "list":
        return { ...b, items: b.items.map((it) => ({ ...it, inline: parseInline(it.raw) })) };
      case "quote":
        return { ...b, children: inlineStage(b.children) };
      default:
        return b;
    }
  });
}
