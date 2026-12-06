import { InlineNode } from '../types';
import { escapeHtml, safeUrl } from './escape';

export function renderInline(nodes: InlineNode[]): string {
  return nodes.map((n) => {
    switch (n.type) {
      case 'text': return escapeHtml(n.value);
      case 'code': return `<code>${escapeHtml(n.value)}</code>`;
      case 'strong': return `<strong>${renderInline(n.children)}</strong>`;
      case 'em': return `<em>${renderInline(n.children)}</em>`;
      case 'link': return `<a href="${escapeHtml(safeUrl(n.href))}">${renderInline(n.children)}</a>`;
      case 'image': return `<img src="${escapeHtml(safeUrl(n.src))}" alt="${escapeHtml(n.alt)}">`;
      case 'br': return '<br>\n';
    }
  }).join('');
}
