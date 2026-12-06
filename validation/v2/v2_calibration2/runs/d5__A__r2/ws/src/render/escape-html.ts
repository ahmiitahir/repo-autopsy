const MAP: Record<string, string> = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };

export function escapeHtml(s: string): string {
  return s.replace(/[&<>"']/g, (c) => MAP[c]);
}

/** Block dangerous URL schemes such as javascript:. */
export function safeUrl(url: string): string {
  const u = url.replace(/[\u0000- ]/g, "");
  return /^(javascript|vbscript|data):/i.test(u) ? "#" : url;
}
