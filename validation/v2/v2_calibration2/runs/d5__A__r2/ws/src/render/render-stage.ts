import { Block } from "../types";
import { renderBlock } from "./render-block";

/** Stage 4: block tree -> HTML string. */
export function renderStage(blocks: Block[]): string {
  return blocks.map(renderBlock).join("\n") + "\n";
}
