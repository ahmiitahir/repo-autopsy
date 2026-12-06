/** Normalise newlines and tabs, and split into lines. */
export function toLines(source: string): string[] {
  return source.replace(/\r\n?/g, "\n").replace(/\t/g, "    ").split("\n");
}
