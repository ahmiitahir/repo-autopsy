import { Stage } from '../pipeline/stage';
import { RichBlock } from '../types';
import { renderBlocks } from './blockRenderer';

/** Stage 4: formatted block tree -> HTML string. */
export const renderStage: Stage<RichBlock[], string> = {
  name: 'render',
  run: (blocks) => renderBlocks(blocks) + '\n',
};
