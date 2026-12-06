import { defaultPipeline } from "./pipeline/default-pipeline";

export function markdownToHtml(markdown: string): string {
  return defaultPipeline.execute(markdown);
}
