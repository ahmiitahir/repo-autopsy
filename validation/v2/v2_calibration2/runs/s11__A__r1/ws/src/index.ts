import express from "express";

const BASE = "http://site.invalid";

/** Returns a safe same-site path (with query/hash) or "/" if `next` is not one. */
export function safeNext(next: unknown): string {
  if (typeof next !== "string" || next.length === 0) return "/";
  // Must be an absolute path; reject protocol-relative ("//") and backslash tricks ("/\").
  if (next[0] !== "/" || next[1] === "/" || next[1] === "\\") return "/";
  // Reject backslashes and control chars/whitespace (browsers strip tabs/newlines, enabling "/\t/evil.com").
  if (/[\\\u0000- \u007f-\u009f]/.test(next)) return "/";
  try {
    const u = new URL(next, BASE);
    if (u.origin !== BASE) return "/";
    return u.pathname + u.search + u.hash;
  } catch {
    return "/";
  }
}

const app = express();

app.get("/r", (req, res) => {
  res.redirect(302, safeNext(req.query.next));
});

const port = Number(process.env.PORT) || 3000;
app.listen(port, () => console.log(`listening on ${port}`));
