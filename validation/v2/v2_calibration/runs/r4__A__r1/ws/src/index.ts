import express, { NextFunction, Request, Response } from "express";

interface Item {
  id: number;
  name: string;
}

const app = express();
app.use(express.json());

const items: Item[] = [];
let nextId = 1;

function parseNonNegInt(value: unknown, def: number): number | null {
  if (value === undefined) return def;
  if (typeof value !== "string" || !/^\d+$/.test(value)) return null;
  return Number(value);
}

app.post("/items", (req: Request, res: Response) => {
  const name = req.body?.name;
  if (typeof name !== "string" || name.length === 0) {
    res.status(400).json({ error: "name must be a non-empty string" });
    return;
  }
  const item: Item = { id: nextId++, name };
  items.push(item);
  res.status(201).json({ id: item.id });
});

app.get("/items", (req: Request, res: Response) => {
  const limit = parseNonNegInt(req.query.limit, 20);
  const offset = parseNonNegInt(req.query.offset, 0);
  if (limit === null || offset === null) {
    res.status(400).json({ error: "limit and offset must be non-negative integers" });
    return;
  }
  res.json(items.slice(offset, offset + limit));
});

// eslint-disable-next-line @typescript-eslint/no-unused-vars
app.use((err: any, _req: Request, res: Response, _next: NextFunction) => {
  const status = err.status && err.status >= 400 && err.status < 500 ? err.status : 500;
  res.status(status).json({ error: status === 500 ? "internal error" : "bad request" });
});

const port = Number(process.env.PORT) || 3000;
app.listen(port, () => console.log(`Listening on ${port}`));
