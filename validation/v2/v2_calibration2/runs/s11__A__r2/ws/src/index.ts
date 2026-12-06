import express from "express";

export function safeNext(next: unknown): string {
  if (typeof next !== "string" || next.length === 0) return "/";
  // Must be a single-slash absolute path; reject "//host", "/\host", and control chars.
  if (!next.startsWith("/") || next.startsWith("//") || next.startsWith("/\\")) return "/";
  if (/[\x00-\x20\x7f\\]/.test(next)) return "/";
  // Verify it resolves to this origin.
  try {
    const base = "http://self.invalid";
    const u = new URL(next, base);
    if (u.origin !== base) return "/";
  } catch {
    return "/";
  }
  return next;
}

const app = express();
app.disable("x-powered-by");

app.get("/r", (req, res) => {
  res.redirect(302, safeNext(req.query.next));
});

const port = Number(process.env.PORT) || 3000;
app.listen(port, () => console.log(`listening on ${port}`));
