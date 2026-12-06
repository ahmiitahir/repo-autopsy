import { Block } from "../types";

type ListBlock = Extract<Block, { type: "list" }>;

/** Normalise list numbering: ordered lists keep their start; unordered use 1. */
export function formatList(list: ListBlock): ListBlock {
  const start = list.ordered && list.start >= 0 ? list.start : 1;
  return { ...list, start };
}
