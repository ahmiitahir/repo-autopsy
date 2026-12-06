import { Block } from '../types';

/** Rebuilds a block tree, converting every inline-content field with `fn`. */
export function mapContent<A, B>(blocks: Block<A>[], fn: (content: A) => B): Block<B>[] {
  return blocks.map((b): Block<B> => {
    switch (b.type) {
      case 'heading': return { ...b, content: fn(b.content) };
      case 'paragraph': return { ...b, content: fn(b.content) };
      case 'blockquote': return { ...b, children: mapContent(b.children, fn) };
      case 'list':
        return {
          ...b,
          items: b.items.map((it) => ({ content: fn(it.content), children: mapContent(it.children, fn) })),
        };
      default: return b;
    }
  });
}
