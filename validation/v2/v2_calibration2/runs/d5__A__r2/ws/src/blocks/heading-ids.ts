import { InlineNode } from "../types";

export function plainText(nodes: InlineNode[]): string {
  return nodes.map((n) => {
    switch (n.type) {
      case "text": case "code": return n.value;
      case "image": return n.alt;
      default: return plainText(n.children);
    }
  }).join("");
}

export function slugify(s: string): string {
  return s.toLowerCase().replace(/[^a-z0-9\s-]/g, "").trim().replace(/\s+/g, "-") || "section";
}

/** Returns a slug unique within `used`, and records it. */
export function uniqueSlug(s: string, used: Map<string, number>): string {
  const base = slugify(s);
  const n = used.get(base) ?? 0;
  used.set(base, n + 1);
  return n === 0 ? base : `${base}-${n}`;
}
