import { InlineNode } from "../types";

export interface Match { node: InlineNode; end: number }

export function matchCodeSpan(text: string, pos: number): Match | null {
  let ticks = 0;
  while (text[pos + ticks] === "`") ticks++;
  const fence = "`".repeat(ticks);
  const close = text.indexOf(fence, pos + ticks);
  if (close === -1) return null;
  const value = text.slice(pos + ticks, close).replace(/\n/g, " ").trim();
  return { node: { type: "code", value }, end: close + ticks };
}
