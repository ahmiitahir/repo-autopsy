// Layers: index.ts -> app.ts (routes + in-memory store)
import express, { Express, NextFunction, Request, Response } from "express";

interface Item { id: number; name: string }

// Returns a non-negative integer, the fallback if absent, or null if invalid.
function parseCount(raw: unknown, fallback: number): number | null {
  if (raw === undefined) return fallback;
  if (typeof raw !== "string" || !/^\d+$/.test(raw)) return null;
  const n = Number(raw);
  return Number.isSafeInteger(n) ? n : null;
}

export function createApp(): Express {
  const app = express();
  const items: Item[] = [];
  app.use(express.json());

  app.post("/items", (req: Request, res: Response) => {
    const name = req.body?.name;
    if (typeof name !== "string" || name.trim() === "") {
      res.status(400).json({ error: "name must be a non-empty string" });
      return;
    }
    const item = { id: items.length + 1, name };
    items.push(item);
    res.status(201).json({ id: item.id });
  });

  app.get("/items", (req: Request, res: Response) => {
    const limit = parseCount(req.query.limit, 20);
    const offset = parseCount(req.query.offset, 0);
    if (limit === null || offset === null) {
      res.status(400).json({ error: "limit and offset must be non-negative integers" });
      return;
    }
    res.json(items.slice(offset, offset + limit));
  });

  // Malformed JSON and other errors -> JSON responses
  app.use((err: any, _req: Request, res: Response, _next: NextFunction) => {
    const status = err?.status >= 400 && err?.status < 500 ? err.status : 500;
    res.status(status).json({ error: status === 500 ? "internal error" : "bad request" });
  });
  return app;
}
