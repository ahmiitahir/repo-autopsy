import { Block } from "../types";
import { plainText, uniqueSlug } from "./heading-ids";
import { formatList } from "./list-format";

/** Stage 3: block-level formatting (heading ids, list normalisation). */
export function blockFormatStage(blocks: Block[]): Block[] {
  const used = new Map<string, number>();
  const walk = (bs: Block[]): Block[] =>
    bs.map((b): Block => {
      if (b.type === "heading") return { ...b, id: uniqueSlug(plainText(b.inline), used) };
      if (b.type === "list") return formatList(b);
      if (b.type === "quote") return { ...b, children: walk(b.children) };
      return b;
    });
  return walk(blocks);
}
