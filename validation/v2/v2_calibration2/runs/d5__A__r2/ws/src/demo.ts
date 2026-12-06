import { markdownToHtml } from "./index";
import { SAMPLE } from "./sample";

console.log("--- Markdown ---\n" + SAMPLE);
console.log("--- HTML ---\n" + markdownToHtml(SAMPLE));
