import { Pipeline } from './pipeline';
import { parseStage } from '../parsing/parseStage';
import { inlineStage } from '../inline/inlineStage';
import { blockStage } from '../block/blockStage';
import { renderStage } from '../render/renderStage';

/** parse -> inline -> block -> render */
export const defaultPipeline = Pipeline.start<string>()
  .then(parseStage)
  .then(inlineStage)
  .then(blockStage)
  .then(renderStage);
