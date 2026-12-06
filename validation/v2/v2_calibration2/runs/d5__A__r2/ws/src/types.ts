export type InlineNode =
  | { type: "text"; value: string }
  | { type: "code"; value: string }
  | { type: "em"; children: InlineNode[] }
  | { type: "strong"; children: InlineNode[] }
  | { type: "link"; href: string; children: InlineNode[] }
  | { type: "image"; src: string; alt: string };

export interface ListItem {
  raw: string;
  inline: InlineNode[];
}

export type Block =
  | { type: "heading"; level: number; raw: string; inline: InlineNode[]; id?: string }
  | { type: "paragraph"; raw: string; inline: InlineNode[] }
  | { type: "code"; lang: string; text: string }
  | { type: "list"; ordered: boolean; start: number; items: ListItem[] }
  | { type: "quote"; children: Block[] }
  | { type: "hr" };

export type Stage<I, O> = (input: I) => O;
