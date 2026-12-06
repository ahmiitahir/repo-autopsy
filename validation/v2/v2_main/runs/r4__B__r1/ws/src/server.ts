import express, { NextFunction, Request, Response } from "express";

interface Item {
  id: number;
  name: string;
}

const items: Item[] = [];
let nextId = 1;

const DEFAULT_LIMIT = 20;

function parseNonNegativeInt(value: unknown, fallback: number): number | null {
  if (value === undefined) return fallback;
  if (typeof value !== "string" || !/^\d+$/.test(value)) return null;
  return Number(value);
}

const app = express();
app.use(express.json());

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
  const limit = parseNonNegativeInt(req.query.limit, DEFAULT_LIMIT);
  const offset = parseNonNegativeInt(req.query.offset, 0);
  if (limit === null || offset === null) {
    res.status(400).json({ error: "limit and offset must be non-negative integers" });
    return;
  }
  res.json(items.slice(offset, offset + limit));
});

// Malformed JSON and other errors -> JSON responses
app.use((err: any, _req: Request, res: Response, _next: NextFunction) => {
  const status = err.status && err.status >= 400 && err.status < 500 ? err.status : 500;
  res.status(status).json({ error: status === 500 ? "internal error" : "invalid request" });
});

const port = Number(process.env.PORT) || 3000;
app.listen(port, () => console.log(`Listening on ${port}`));
