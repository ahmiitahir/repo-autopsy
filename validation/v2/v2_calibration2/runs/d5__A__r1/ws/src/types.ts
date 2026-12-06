/** Shared AST types. Blocks are generic over their content type `C`:
 *  `string` after parsing, `InlineNode[]` after inline formatting. */

export type InlineNode =
  | { type: 'text'; value: string }
  | { type: 'code'; value: string }
  | { type: 'strong'; children: InlineNode[] }
  | { type: 'em'; children: InlineNode[] }
  | { type: 'link'; href: string; children: InlineNode[] }
  | { type: 'image'; src: string; alt: string }
  | { type: 'br' };

export interface ListItem<C> {
  content: C;
  children: Block<C>[];
}

export type Block<C> =
  | { type: 'heading'; level: number; content: C; id?: string }
  | { type: 'paragraph'; content: C }
  | { type: 'code'; lang: string; value: string }
  | { type: 'blockquote'; children: Block<C>[] }
  | { type: 'list'; ordered: boolean; start: number; items: ListItem<C>[] }
  | { type: 'hr' };

/** Output of the parsing stage: inline content is still raw text. */
export type RawBlock = Block<string>;
/** Output of inline formatting: inline content is a node tree. */
export type RichBlock = Block<InlineNode[]>;
