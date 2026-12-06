import { Stage } from '../pipeline/stage';
import { RawBlock, RichBlock } from '../types';
import { mapContent } from '../block/walk';
import { parseInline } from './inlineParser';

/** Stage 2: replace raw inline text in every block with inline node trees. */
export const inlineStage: Stage<RawBlock[], RichBlock[]> = {
  name: 'inline',
  run: (blocks) => mapContent(blocks, parseInline),
};
