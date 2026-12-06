import express, { NextFunction, Request, Response } from "express";
import path from "path";
import { Worker } from "worker_threads";

interface Item { id: number; title: string }

const MAX_PATTERN_LENGTH = 200;
const MATCH_TIMEOUT_MS = 1000;

export const app = express();
app.use(express.json({ limit: "100kb" }));

const items: Item[] = [];
let nextId = 1;

app.post("/items", (req: Request, res: Response) => {
  const title = req.body?.title;
  if (typeof title !== "string" || title.length === 0) {
    return res.status(400).json({ error: "title must be a non-empty string" });
  }
  const item: Item = { id: nextId++, title };
  items.push(item);
  res.status(201).json(item);
});

// Runs the regex in a worker so a catastrophic pattern can be aborted.
function matchAll(pattern: string, titles: string[]): Promise<boolean[]> {
  return new Promise((resolve, reject) => {
    const worker = new Worker(path.join(__dirname, "matchWorker.js"), {
      workerData: { pattern, titles },
    });
    const timer = setTimeout(() => {
      worker.terminate();
      reject(new Error("timeout"));
    }, MATCH_TIMEOUT_MS);
    worker.once("message", (m: boolean[]) => { clearTimeout(timer); resolve(m); });
    worker.once("error", (e) => { clearTimeout(timer); reject(e); });
  });
}

app.get("/items", async (req: Request, res: Response) => {
  const pattern = req.query.pattern;
  if (typeof pattern !== "string") {
    return res.status(400).json({ error: "pattern query parameter is required" });
  }
  if (pattern.length > MAX_PATTERN_LENGTH) {
    return res.status(400).json({ error: "pattern too long" });
  }
  try {
    new RegExp(pattern, "i");
  } catch {
    return res.status(400).json({ error: "invalid regular expression" });
  }
  try {
    const flags = await matchAll(pattern, items.map((i) => i.title));
    res.json(items.filter((_, idx) => flags[idx]));
  } catch {
    res.status(400).json({ error: "pattern too expensive to evaluate" });
  }
});

app.use((err: any, _req: Request, res: Response, _next: NextFunction) => {
  const status = err.status && err.status >= 400 && err.status < 500 ? err.status : 500;
  res.status(status).json({ error: status === 500 ? "internal error" : "bad request" });
});

if (require.main === module) {
  const port = Number(process.env.PORT) || 3000;
  app.listen(port, () => console.log(`listening on ${port}`));
}
