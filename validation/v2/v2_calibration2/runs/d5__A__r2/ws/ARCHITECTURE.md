# Architecture

A small Markdown-to-HTML converter built as a pipeline of four stages. Each stage is a plain function; `Pipeline` chains them with type checking between steps.

```
markdown string
   │  parse        (src/parsing)  -> block tree, inline content still raw text
   │  inline       (src/inline)   -> fills inline nodes: em, strong, code, link, image
   │  block format (src/blocks)   -> heading ids (deduped), list numbering
   ▼  render       (src/render)   -> escaped HTML string
```

Data shapes (`Block`, `InlineNode`, `Stage`) live in `src/types.ts`. The stages are assembled in `src/pipeline/default-pipeline.ts`, and `src/index.ts` exposes `markdownToHtml()`.

Run `npm start` for the demo, `npm test` for tests (node:test via tsx), `npm run typecheck` for type checking.

## Source files

- `src/blocks/block-stage.ts` — Stage 3: assigns heading ids and formats lists.
- `src/blocks/heading-ids.ts` — Plain-text extraction and unique slug generation for heading ids.
- `src/blocks/list-format.ts` — Normalises list start numbers.
- `src/demo.ts` — Demo script run by `npm start`; converts the sample and prints both sides.
- `src/index.ts` — Public entry point exporting `markdownToHtml`.
- `src/inline/code-span.ts` — Matches backtick code spans; also defines the shared `Match` type.
- `src/inline/emphasis.ts` — Matches `*`/`_` emphasis and strong spans.
- `src/inline/inline-parser.ts` — Scans text and combines the inline matchers into inline nodes.
- `src/inline/inline-stage.ts` — Stage 2: runs the inline parser over every block's raw text.
- `src/inline/links.ts` — Matches links and images.
- `src/parsing/block-parser.ts` — Line-based parser producing the block tree (headings, lists, quotes, code, hr, paragraphs).
- `src/parsing/normalize.ts` — Normalises newlines/tabs and splits source into lines.
- `src/parsing/parse-stage.ts` — Stage 1: wraps the block parser as a pipeline stage.
- `src/parsing/patterns.ts` — Regular expressions that recognise block syntax.
- `src/pipeline/default-pipeline.ts` — Wires the four stages into the default pipeline.
- `src/pipeline/pipeline.ts` — Generic typed `Pipeline` class that chains stages.
- `src/render/escape-html.ts` — HTML escaping and unsafe-URL-scheme blocking.
- `src/render/render-block.ts` — Renders block nodes to HTML.
- `src/render/render-inline.ts` — Renders inline nodes to HTML.
- `src/render/render-stage.ts` — Stage 4: renders the whole block tree to an HTML string.
- `src/sample.ts` — Sample Markdown document used by the demo.
- `src/types.ts` — Shared types: `Block`, `InlineNode`, `ListItem`, `Stage`.
- `tests/convert.test.ts` — Tests for the full conversion and the block/inline parsers.

## Dependencies

Internal imports only (`from_file -> to_file`, meaning from_file imports to_file).

`src/blocks/block-stage.ts` -> `src/types.ts`
`src/blocks/block-stage.ts` -> `src/blocks/heading-ids.ts`
`src/blocks/block-stage.ts` -> `src/blocks/list-format.ts`
`src/blocks/heading-ids.ts` -> `src/types.ts`
`src/blocks/list-format.ts` -> `src/types.ts`
`src/demo.ts` -> `src/index.ts`
`src/demo.ts` -> `src/sample.ts`
`src/index.ts` -> `src/pipeline/default-pipeline.ts`
`src/inline/code-span.ts` -> `src/types.ts`
`src/inline/emphasis.ts` -> `src/types.ts`
`src/inline/emphasis.ts` -> `src/inline/code-span.ts`
`src/inline/inline-parser.ts` -> `src/types.ts`
`src/inline/inline-parser.ts` -> `src/inline/code-span.ts`
`src/inline/inline-parser.ts` -> `src/inline/emphasis.ts`
`src/inline/inline-parser.ts` -> `src/inline/links.ts`
`src/inline/inline-stage.ts` -> `src/types.ts`
`src/inline/inline-stage.ts` -> `src/inline/inline-parser.ts`
`src/inline/links.ts` -> `src/types.ts`
`src/inline/links.ts` -> `src/inline/code-span.ts`
`src/parsing/block-parser.ts` -> `src/types.ts`
`src/parsing/block-parser.ts` -> `src/parsing/normalize.ts`
`src/parsing/block-parser.ts` -> `src/parsing/patterns.ts`
`src/parsing/parse-stage.ts` -> `src/types.ts`
`src/parsing/parse-stage.ts` -> `src/parsing/block-parser.ts`
`src/pipeline/default-pipeline.ts` -> `src/pipeline/pipeline.ts`
`src/pipeline/default-pipeline.ts` -> `src/parsing/parse-stage.ts`
`src/pipeline/default-pipeline.ts` -> `src/inline/inline-stage.ts`
`src/pipeline/default-pipeline.ts` -> `src/blocks/block-stage.ts`
`src/pipeline/default-pipeline.ts` -> `src/render/render-stage.ts`
`src/pipeline/pipeline.ts` -> `src/types.ts`
`src/render/render-block.ts` -> `src/types.ts`
`src/render/render-block.ts` -> `src/render/escape-html.ts`
`src/render/render-block.ts` -> `src/render/render-inline.ts`
`src/render/render-inline.ts` -> `src/types.ts`
`src/render/render-inline.ts` -> `src/render/escape-html.ts`
`src/render/render-stage.ts` -> `src/types.ts`
`src/render/render-stage.ts` -> `src/render/render-block.ts`
`tests/convert.test.ts` -> `src/index.ts`
`tests/convert.test.ts` -> `src/inline/inline-parser.ts`
`tests/convert.test.ts` -> `src/parsing/block-parser.ts`
