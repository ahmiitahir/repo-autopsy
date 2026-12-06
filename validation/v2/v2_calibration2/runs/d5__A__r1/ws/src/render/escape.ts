const MAP: Record<string, string> = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };

export function escapeHtml(s: string): string {
  return s.replace(/[&<>"']/g, (c) => MAP[c]);
}

/** Blocks javascript:, data: and vbscript: URLs in links and images. */
export function safeUrl(url: string): string {
  const cleaned = url.replace(/[\u0000- ]/g, '').toLowerCase();
  return /^(javascript|vbscript|data):/.test(cleaned) ? '#' : url;
}
