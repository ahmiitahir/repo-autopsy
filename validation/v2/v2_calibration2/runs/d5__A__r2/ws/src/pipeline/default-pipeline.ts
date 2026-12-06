import { Pipeline } from "./pipeline";
import { parseStage } from "../parsing/parse-stage";
import { inlineStage } from "../inline/inline-stage";
import { blockFormatStage } from "../blocks/block-stage";
import { renderStage } from "../render/render-stage";

/** markdown -> blocks -> blocks+inline -> formatted blocks -> html */
export const defaultPipeline = Pipeline.start<string>()
  .pipe(parseStage)
  .pipe(inlineStage)
  .pipe(blockFormatStage)
  .pipe(renderStage);
