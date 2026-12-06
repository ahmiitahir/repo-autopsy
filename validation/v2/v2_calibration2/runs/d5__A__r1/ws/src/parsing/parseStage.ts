import { Stage } from '../pipeline/stage';
import { RawBlock } from '../types';
import { parseBlocks } from './blockParser';

/** Stage 1: Markdown source text -> block tree with raw inline text. */
export const parseStage: Stage<string, RawBlock[]> = {
  name: 'parse',
  run: parseBlocks,
};
