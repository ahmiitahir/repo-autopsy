import { InlineNode } from '../types';

export function plainText(nodes: InlineNode[]): string {
  return nodes.map((n) => {
    switch (n.type) {
      case 'text': case 'code': return n.value;
      case 'image': return n.alt;
      case 'br': return ' ';
      default: return plainText(n.children);
    }
  }).join('');
}

export function slugify(text: string): string {
  return text.toLowerCase().trim().replace(/[^\w\s-]/g, '').replace(/\s+/g, '-') || 'section';
}

/** Returns a slugger that de-duplicates by appending -1, -2, ... */
export function createSlugger(): (text: string) => string {
  const seen = new Map<string, number>();
  return (text) => {
    const base = slugify(text);
    const n = seen.get(base) ?? 0;
    seen.set(base, n + 1);
    return n === 0 ? base : `${base}-${n}`;
  };
}
