import { defaultPipeline } from './pipeline/defaultPipeline';

/** Convert a Markdown string to an HTML string. */
export function convert(markdown: string): string {
  return defaultPipeline.run(markdown);
}

export { defaultPipeline };
