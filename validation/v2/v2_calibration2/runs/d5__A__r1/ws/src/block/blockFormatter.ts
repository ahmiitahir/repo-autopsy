import { RichBlock } from '../types';
import { createSlugger, plainText } from './slugify';

/** Document-level block clean-up: unique heading ids, empty-paragraph removal. */
export function formatBlocks(blocks: RichBlock[]): RichBlock[] {
  const slug = createSlugger();
  const walk = (list: RichBlock[]): RichBlock[] =>
    list
      .filter((b) => !(b.type === 'paragraph' && b.content.length === 0))
      .map((b): RichBlock => {
        switch (b.type) {
          case 'heading': return { ...b, id: slug(plainText(b.content)) };
          case 'blockquote': return { ...b, children: walk(b.children) };
          case 'list': return { ...b, items: b.items.map((it) => ({ ...it, children: walk(it.children) })) };
          default: return b;
        }
      });
  return walk(blocks);
}
