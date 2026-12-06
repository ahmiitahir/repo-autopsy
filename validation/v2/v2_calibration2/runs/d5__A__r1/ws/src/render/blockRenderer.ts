import { RichBlock } from '../types';
import { escapeHtml } from './escape';
import { renderInline } from './inlineRenderer';

export function renderBlocks(blocks: RichBlock[]): string {
  return blocks.map(renderBlock).join('\n');
}

function renderBlock(b: RichBlock): string {
  switch (b.type) {
    case 'heading': {
      const id = b.id ? ` id="${escapeHtml(b.id)}"` : '';
      return `<h${b.level}${id}>${renderInline(b.content)}</h${b.level}>`;
    }
    case 'paragraph': return `<p>${renderInline(b.content)}</p>`;
    case 'code': {
      const cls = b.lang ? ` class="language-${escapeHtml(b.lang)}"` : '';
      return `<pre><code${cls}>${escapeHtml(b.value)}\n</code></pre>`;
    }
    case 'hr': return '<hr>';
    case 'blockquote': return `<blockquote>\n${renderBlocks(b.children)}\n</blockquote>`;
    case 'list': {
      const tag = b.ordered ? 'ol' : 'ul';
      const start = b.ordered && b.start !== 1 ? ` start="${b.start}"` : '';
      const items = b.items.map((it) => {
        const nested = it.children.length ? `\n${renderBlocks(it.children)}\n` : '';
        return `<li>${renderInline(it.content)}${nested}</li>`;
      });
      return `<${tag}${start}>\n${items.join('\n')}\n</${tag}>`;
    }
  }
}
