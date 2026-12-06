export const HEADING = /^(#{1,6})\s+(.*?)\s*#*\s*$/;
export const FENCE = /^```\s*(\S*)\s*$/;
export const HR = /^\s{0,3}([-*_])(\s*\1){2,}\s*$/;
export const QUOTE = /^\s{0,3}>\s?(.*)$/;
export const UL_ITEM = /^\s{0,3}[-*+]\s+(.*)$/;
export const OL_ITEM = /^\s{0,3}(\d{1,9})[.)]\s+(.*)$/;
export const BLANK = /^\s*$/;
