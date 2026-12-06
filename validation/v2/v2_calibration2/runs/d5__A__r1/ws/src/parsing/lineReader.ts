/** Normalises newlines and tabs, then splits a document into lines. */
export function readLines(source: string): string[] {
  return source.replace(/\r\n?/g, '\n').replace(/\t/g, '    ').split('\n');
}

export function isBlank(line: string): boolean {
  return line.trim() === '';
}
