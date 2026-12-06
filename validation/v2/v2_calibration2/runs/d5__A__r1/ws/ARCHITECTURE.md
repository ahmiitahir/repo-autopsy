# Architecture

A small Markdown-to-HTML converter written as a pipeline of four stages. Each stage is a `Stage<I, O>` (a name plus a pure `run` function), and `Pipeline` chains them with type checking between neighbours:

```
string --parse--> RawBlock[] --inline--> RichBlock[] --block--> RichBlock[] --render--> string (HTML)
```

1. **parse** (`src/parsing/`) finds block structure (headings, lists, quotes, code fences, rules, paragraphs). Inline text stays as raw strings.
2. **inline** (`src/inline/`) turns each raw string into `InlineNode[]` (emphasis, code spans, links, images, line breaks).
3. **block** (`src/block/`) formats the whole block tree: unique heading ids, removal of empty paragraphs.
4. **render** (`src/render/`) writes HTML, escaping text and blocking `javascript:`/`data:` URLs.

The AST types in `src/types.ts` are generic over the content type, so `Block<string>` (after parse) and `Block<InlineNode[]>` (after inline) share one definition.

Run the demo with `npm start`, the tests with `npm test`. Both compile with `tsc` into `dist/` first. To add a stage, write a `Stage` and add a `.then(...)` in `src/pipeline/defaultPipeline.ts`.

## Source files

### Core
- `src/types.ts` — shared AST types (inline nodes and generic blocks).
- `src/index.ts` — public entry point exposing `convert()` and the default pipeline.

### Pipeline
- `src/pipeline/stage.ts` — the `Stage<I, O>` interface.
- `src/pipeline/pipeline.ts` — the `Pipeline` class that chains stages.
- `src/pipeline/defaultPipeline.ts` — wires parse, inline, block and render into the default pipeline.

### Parsing (stage 1)
- `src/parsing/patterns.ts` — regular expressions for block-level syntax.
- `src/parsing/lineReader.ts` — newline/tab normalisation and line splitting.
- `src/parsing/blockParser.ts` — recursive line-based block parser (lists, quotes, fences, headings).
- `src/parsing/parseStage.ts` — wraps the block parser as the `parse` stage.

### Inline formatting (stage 2)
- `src/inline/codeSpan.ts` — matches backtick code spans; also defines the shared `Match` type.
- `src/inline/emphasis.ts` — matches `*em*` and `**strong**` (and underscore forms).
- `src/inline/linkParser.ts` — matches links and images.
- `src/inline/inlineParser.ts` — the inline scanner that combines the matchers and handles escapes and line breaks.
- `src/inline/inlineStage.ts` — applies the inline parser to every block as the `inline` stage.

### Block formatting (stage 3)
- `src/block/walk.ts` — `mapContent`, a generic tree walk that converts block content types.
- `src/block/slugify.ts` — plain-text extraction and unique slug generation for heading ids.
- `src/block/blockFormatter.ts` — assigns heading ids and drops empty paragraphs.
- `src/block/blockStage.ts` — wraps the formatter as the `block` stage.

### Rendering (stage 4)
- `src/render/escape.ts` — HTML escaping and unsafe-URL filtering.
- `src/render/inlineRenderer.ts` — renders inline nodes to HTML.
- `src/render/blockRenderer.ts` — renders blocks to HTML.
- `src/render/renderStage.ts` — wraps the block renderer as the `render` stage.

### Demo
- `src/demo/sample.ts` — sample Markdown document used by the demo.
- `src/demo/demo.ts` — script run by `npm start`; prints the stages, the Markdown and the HTML.

### Tests
- `tests/inline.test.ts` — tests for inline parsing and rendering.
- `tests/convert.test.ts` — end-to-end and parser tests for the pipeline.

## Dependencies

Each line means the first file imports the second. Type-only imports are included.

- `src/block/blockFormatter.ts -> src/block/slugify.ts`
- `src/block/blockFormatter.ts -> src/types.ts`
- `src/block/blockStage.ts -> src/block/blockFormatter.ts`
- `src/block/blockStage.ts -> src/pipeline/stage.ts`
- `src/block/blockStage.ts -> src/types.ts`
- `src/block/slugify.ts -> src/types.ts`
- `src/block/walk.ts -> src/types.ts`
- `src/demo/demo.ts -> src/demo/sample.ts`
- `src/demo/demo.ts -> src/index.ts`
- `src/index.ts -> src/pipeline/defaultPipeline.ts`
- `src/inline/codeSpan.ts -> src/types.ts`
- `src/inline/emphasis.ts -> src/inline/codeSpan.ts`
- `src/inline/emphasis.ts -> src/types.ts`
- `src/inline/inlineParser.ts -> src/inline/codeSpan.ts`
- `src/inline/inlineParser.ts -> src/inline/emphasis.ts`
- `src/inline/inlineParser.ts -> src/inline/linkParser.ts`
- `src/inline/inlineParser.ts -> src/types.ts`
- `src/inline/inlineStage.ts -> src/block/walk.ts`
- `src/inline/inlineStage.ts -> src/inline/inlineParser.ts`
- `src/inline/inlineStage.ts -> src/pipeline/stage.ts`
- `src/inline/inlineStage.ts -> src/types.ts`
- `src/inline/linkParser.ts -> src/inline/codeSpan.ts`
- `src/inline/linkParser.ts -> src/types.ts`
- `src/parsing/blockParser.ts -> src/parsing/lineReader.ts`
- `src/parsing/blockParser.ts -> src/parsing/patterns.ts`
- `src/parsing/blockParser.ts -> src/types.ts`
- `src/parsing/parseStage.ts -> src/parsing/blockParser.ts`
- `src/parsing/parseStage.ts -> src/pipeline/stage.ts`
- `src/parsing/parseStage.ts -> src/types.ts`
- `src/pipeline/defaultPipeline.ts -> src/block/blockStage.ts`
- `src/pipeline/defaultPipeline.ts -> src/inline/inlineStage.ts`
- `src/pipeline/defaultPipeline.ts -> src/parsing/parseStage.ts`
- `src/pipeline/defaultPipeline.ts -> src/pipeline/pipeline.ts`
- `src/pipeline/defaultPipeline.ts -> src/render/renderStage.ts`
- `src/pipeline/pipeline.ts -> src/pipeline/stage.ts`
- `src/render/blockRenderer.ts -> src/render/escape.ts`
- `src/render/blockRenderer.ts -> src/render/inlineRenderer.ts`
- `src/render/blockRenderer.ts -> src/types.ts`
- `src/render/inlineRenderer.ts -> src/render/escape.ts`
- `src/render/inlineRenderer.ts -> src/types.ts`
- `src/render/renderStage.ts -> src/pipeline/stage.ts`
- `src/render/renderStage.ts -> src/render/blockRenderer.ts`
- `src/render/renderStage.ts -> src/types.ts`
- `tests/convert.test.ts -> src/index.ts`
- `tests/convert.test.ts -> src/parsing/blockParser.ts`
- `tests/inline.test.ts -> src/inline/inlineParser.ts`
- `tests/inline.test.ts -> src/render/inlineRenderer.ts`
