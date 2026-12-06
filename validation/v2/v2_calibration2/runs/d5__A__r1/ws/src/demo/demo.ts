import { convert, defaultPipeline } from '../index';
import { SAMPLE } from './sample';

console.log(`Pipeline stages: ${defaultPipeline.stageNames.join(' -> ')}\n`);
console.log('--- Markdown ---');
console.log(SAMPLE);
console.log('--- HTML ---');
console.log(convert(SAMPLE));
