import { Block } from "../types";
import { escapeHtml } from "./escape-html";
import { renderInline } from "./render-inline";

export function renderBlock(b: Block): string {
  switch (b.type) {
    case "heading":
      return `<h${b.level} id="${escapeHtml(b.id ?? "")}">${renderInline(b.inline)}</h${b.level}>`;
    case "paragraph":
      return `<p>${renderInline(b.inline)}</p>`;
    case "code": {
      const cls = b.lang ? ` class="language-${escapeHtml(b.lang)}"` : "";
      return `<pre><code${cls}>${escapeHtml(b.text)}</code></pre>`;
    }
    case "list": {
      const tag = b.ordered ? "ol" : "ul";
      const attr = b.ordered && b.start !== 1 ? ` start="${b.start}"` : "";
      const items = b.items.map((it) => `<li>${renderInline(it.inline)}</li>`).join("\n");
      return `<${tag}${attr}>\n${items}\n</${tag}>`;
    }
    case "quote":
      return `<blockquote>\n${b.children.map(renderBlock).join("\n")}\n</blockquote>`;
    case "hr":
      return "<hr>";
  }
}
