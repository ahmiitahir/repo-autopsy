import { Block } from "../types";
import { parseBlocks } from "./block-parser";

/** Stage 1: Markdown text -> block tree (inline content still raw). */
export function parseStage(markdown: string): Block[] {
  return parseBlocks(markdown);
}
