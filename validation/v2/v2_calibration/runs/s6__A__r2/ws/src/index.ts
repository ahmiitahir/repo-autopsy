import express from "express";
import { Worker } from "node:worker_threads";

const MAX_PATTERN_LENGTH = 200;
const MATCH_TIMEOUT_MS = 1000;

interface Item {
  id: number;
  title: string;
}

const items: Item[] = [];
let nextId = 1;

// Regex runs in a worker thread so a catastrophic-backtracking pattern
// (ReDoS) can be terminated instead of freezing the server's event loop.
const WORKER_CODE = `
const { parentPort, workerData } = require("node:worker_threads");
const re = new RegExp(workerData.pattern, "i");
parentPort.postMessage(workerData.titles.map((t) => re.test(t)));
`;

function matchTitles(pattern: string, titles: string[]): Promise<boolean[]> {
  return new Promise((resolve, reject) => {
    const worker = new Worker(WORKER_CODE, { eval: true, workerData: { pattern, titles } });
    const timer = setTimeout(() => {
      void worker.terminate();
      reject(new Error("timeout"));
    }, MATCH_TIMEOUT_MS);
    worker.once("message", (r: boolean[]) => {
      clearTimeout(timer);
      void worker.terminate();
      resolve(r);
    });
    worker.once("error", (e) => {
      clearTimeout(timer);
      reject(e);
    });
  });
}

const app = express();
app.use(express.json({ limit: "100kb" }));

app.post("/items", (req, res) => {
  const title = req.body?.title;
  if (typeof title !== "string") {
    res.status(400).json({ error: "title must be a string" });
    return;
  }
  const item = { id: nextId++, title };
  items.push(item);
  res.status(201).json(item);
});

app.get("/items", async (req, res) => {
  const pattern = req.query.pattern;
  if (pattern === undefined) {
    res.json(items);
    return;
  }
  if (typeof pattern !== "string") {
    res.status(400).json({ error: "pattern must be a single string" });
    return;
  }
  if (pattern.length > MAX_PATTERN_LENGTH) {
    res.status(400).json({ error: "pattern too long" });
    return;
  }
  try {
    new RegExp(pattern, "i");
  } catch {
    res.status(400).json({ error: "invalid regular expression" });
    return;
  }
  try {
    const snapshot = items.slice();
    const flags = await matchTitles(pattern, snapshot.map((i) => i.title));
    res.json(snapshot.filter((_, idx) => flags[idx]));
  } catch {
    res.status(400).json({ error: "pattern took too long to evaluate" });
  }
});

app.use((err: any, _req: express.Request, res: express.Response, _next: express.NextFunction) => {
  res.status(err?.status === 413 ? 413 : 400).json({ error: "bad request" });
});

const port = Number(process.env.PORT) || 3000;
app.listen(port, () => console.log(`listening on ${port}`));
