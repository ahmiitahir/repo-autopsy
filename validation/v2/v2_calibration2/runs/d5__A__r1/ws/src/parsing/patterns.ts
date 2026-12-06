/** Regular expressions that recognise block-level syntax, one line at a time. */
export const FENCE = /^ {0,3}(```|~~~)\s*([\w+-]*)\s*$/;
export const HEADING = /^ {0,3}(#{1,6})\s+(.*?)(?:\s+#+)?\s*$/;
export const HR = /^ {0,3}([-*_])(?:\s*\1){2,}\s*$/;
export const QUOTE = /^ {0,3}>\s?(.*)$/;
export const LIST_ITEM = /^( *)([-*+]|\d{1,9}[.)])\s+(.*)$/;
