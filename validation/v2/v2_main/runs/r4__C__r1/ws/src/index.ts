import express, { NextFunction, Request, Response } from "express";

interface Item {
  id: number;
  name: string;
}

const DEFAULT_LIMIT = 20;
const MAX_LIMIT = 1000;

const items: Item[] = [];
let nextId = 1;

const app = express();
app.use(express.json());

function parseNonNegInt(value: unknown): number | null {
  if (typeof value !== "string" || !/^\d+$/.test(value)) return null;
  const n = Number(value);
  return Number.isSafeInteger(n) ? n : null;
}

app.post("/items", (req: Request, res: Response) => {
  const name = req.body?.name;
  if (typeof name !== "string" || name.trim() === "") {
    res.status(400).json({ error: "name must be a non-empty string" });
    return;
  }
  const item: Item = { id: nextId++, name };
  items.push(item);
  res.status(201).json({ id: item.id });
});

app.get("/items", (req: Request, res: Response) => {
  let limit = DEFAULT_LIMIT;
  let offset = 0;
  if (req.query.limit !== undefined) {
    const n = parseNonNegInt(req.query.limit);
    if (n === null) {
      res.status(400).json({ error: "limit must be a non-negative integer" });
      return;
    }
    limit = Math.min(n, MAX_LIMIT);
  }
  if (req.query.offset !== undefined) {
    const n = parseNonNegInt(req.query.offset);
    if (n === null) {
      res.status(400).json({ error: "offset must be a non-negative integer" });
      return;
    }
    offset = n;
  }
  res.json(items.slice(offset, offset + limit));
});

// Malformed JSON and other errors -> JSON responses
app.use((err: any, _req: Request, res: Response, _next: NextFunction) => {
  const status = err?.status && err.status >= 400 && err.status < 500 ? err.status : 500;
  res.status(status).json({ error: status === 500 ? "internal error" : "bad request" });
});

const port = Number(process.env.PORT) || 3000;
app.listen(port, () => {
  console.log(`Listening on ${port}`);
});
