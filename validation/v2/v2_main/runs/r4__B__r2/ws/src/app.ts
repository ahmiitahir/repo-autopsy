import express, { Request, Response, NextFunction } from "express";
import { ItemStore } from "./store";

const DEFAULT_LIMIT = 20;
const MAX_LIMIT = 1000;

function parseNonNegInt(raw: unknown, fallback: number): number | null {
  if (raw === undefined) return fallback;
  if (typeof raw !== "string" || !/^\d{1,9}$/.test(raw)) return null;
  return Number(raw);
}

export function createApp(store = new ItemStore()) {
  const app = express();
  app.use(express.json({ limit: "100kb" }));

  app.post("/items", (req: Request, res: Response) => {
    const name = req.body?.name;
    if (typeof name !== "string" || name.trim() === "") {
      res.status(400).json({ error: "name must be a non-empty string" });
      return;
    }
    const item = store.create(name);
    res.status(201).json({ id: item.id });
  });

  app.get("/items", (req: Request, res: Response) => {
    const limit = parseNonNegInt(req.query.limit, DEFAULT_LIMIT);
    const offset = parseNonNegInt(req.query.offset, 0);
    if (limit === null || offset === null) {
      res.status(400).json({ error: "limit and offset must be non-negative integers" });
      return;
    }
    res.json(store.list(Math.min(limit, MAX_LIMIT), offset));
  });

  // Malformed JSON and other errors -> JSON responses
  app.use((err: any, _req: Request, res: Response, _next: NextFunction) => {
    const status = err?.status >= 400 && err?.status < 500 ? err.status : 500;
    res.status(status).json({ error: status === 500 ? "internal error" : "bad request" });
  });

  return app;
}
