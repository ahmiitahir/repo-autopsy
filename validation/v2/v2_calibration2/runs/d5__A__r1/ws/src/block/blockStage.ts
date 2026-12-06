import { Stage } from '../pipeline/stage';
import { RichBlock } from '../types';
import { formatBlocks } from './blockFormatter';

/** Stage 3: block formatting (heading ids, tidy-up) on the inline-formatted tree. */
export const blockStage: Stage<RichBlock[], RichBlock[]> = {
  name: 'block',
  run: formatBlocks,
};
