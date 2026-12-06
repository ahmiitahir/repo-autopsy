import express, { Request, Response } from "express";

interface Comment {
  author: string;
  text: string;
}

const comments: Comment[] = [];
const app = express();
app.use(express.json());

function escapeHtml(s: string): string {
  return s
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

app.post("/comments", (req: Request, res: Response) => {
  const { author, text } = req.body ?? {};
  if (typeof author !== "string" || typeof text !== "string") {
    res.status(400).json({ error: "author and text must be strings" });
    return;
  }
  const comment = { author, text };
  comments.push(comment);
  res.status(201).json(comment);
});

app.get("/comments.html", (_req: Request, res: Response) => {
  const items = comments
    .map(
      (c) =>
        `<li><strong class="author">${escapeHtml(c.author)}</strong>: <span class="text">${escapeHtml(c.text)}</span></li>`
    )
    .join("\n");
  res
    .type("html")
    .send(
      `<!DOCTYPE html>\n<html><head><meta charset="utf-8"><title>Comments</title></head>\n<body><h1>Comments</h1>\n<ul>\n${items}\n</ul></body></html>`
    );
});

const port = Number(process.env.PORT) || 3000;
app.listen(port, () => console.log(`Listening on ${port}`));
