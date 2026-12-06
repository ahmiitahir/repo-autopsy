import express, { NextFunction, Request, Response } from "express";
import AdmZip from "adm-zip";
import fs from "fs";
import path from "path";
import crypto from "crypto";

const DATA_DIR = path.resolve(__dirname, "..", "data");
const MAX_UPLOAD_BYTES = 50 * 1024 * 1024;
const MAX_UNCOMPRESSED_BYTES = 200 * 1024 * 1024;
const MAX_ENTRIES = 10000;
const NAME_RE = /^[A-Za-z0-9][A-Za-z0-9._-]{0,99}$/;

fs.mkdirSync(DATA_DIR, { recursive: true });

/** Resolve rel inside base; returns null if it escapes base. */
function safeJoin(base: string, rel: string): string | null {
  const full = path.resolve(base, rel);
  if (full !== base && !full.startsWith(base + path.sep)) return null;
  return full;
}

const app = express();

app.post(
  "/archives",
  express.raw({ type: "application/zip", limit: MAX_UPLOAD_BYTES }),
  (req: Request, res: Response) => {
    const name = req.query.name;
    if (typeof name !== "string" || !NAME_RE.test(name) || name.includes("..")) {
      return res.status(400).json({ error: "invalid or missing name" });
    }
    if (!Buffer.isBuffer(req.body) || req.body.length === 0) {
      return res
        .status(400)
        .json({ error: "body must be a zip with Content-Type application/zip" });
    }

    let entries: AdmZip.IZipEntry[];
    try {
      entries = new AdmZip(req.body).getEntries();
    } catch {
      return res.status(400).json({ error: "invalid zip file" });
    }
    if (entries.length > MAX_ENTRIES) {
      return res.status(400).json({ error: "too many entries" });
    }

    const tmp = path.join(DATA_DIR, `.tmp-${crypto.randomUUID()}`);
    const target = path.join(DATA_DIR, name);
    try {
      fs.mkdirSync(tmp);
      let total = 0;
      for (const entry of entries) {
        const rel = entry.entryName.replace(/\\/g, "/");
        const dest = safeJoin(tmp, rel);
        if (!dest || path.isAbsolute(rel) || /^[A-Za-z]:/.test(rel)) {
          throw new HttpError(400, "zip entry escapes target directory");
        }
        // Skip symlinks and other special files (unix mode in high 16 bits of attr).
        const type = (entry.attr >>> 16) & 0o170000;
        if (type !== 0 && type !== 0o100000 && type !== 0o040000) continue;
        if (entry.isDirectory) {
          fs.mkdirSync(dest, { recursive: true });
          continue;
        }
        total += entry.header.size;
        if (total > MAX_UNCOMPRESSED_BYTES) {
          throw new HttpError(413, "archive too large when extracted");
        }
        const data = entry.getData();
        if (data.length > entry.header.size) {
          throw new HttpError(400, "corrupt zip entry");
        }
        fs.mkdirSync(path.dirname(dest), { recursive: true });
        fs.writeFileSync(dest, data, { flag: "wx" });
      }
      fs.rmSync(target, { recursive: true, force: true });
      fs.renameSync(tmp, target);
      return res.status(201).json({ name, files: entries.filter((e) => !e.isDirectory).length });
    } catch (err) {
      fs.rmSync(tmp, { recursive: true, force: true });
      if (err instanceof HttpError) {
        return res.status(err.status).json({ error: err.message });
      }
      console.error(err);
      return res.status(500).json({ error: "extraction failed" });
    }
  }
);

app.get("/archives/:name/files/*", (req: Request, res: Response) => {
  const { name } = req.params;
  const rel = (req.params as Record<string, string>)[0];
  if (!NAME_RE.test(name) || !rel) return res.status(404).json({ error: "not found" });
  const root = path.join(DATA_DIR, name);
  const file = safeJoin(root, rel);
  if (!file || file === root) return res.status(404).json({ error: "not found" });
  try {
    const real = fs.realpathSync(file);
    if (!real.startsWith(fs.realpathSync(root) + path.sep) || !fs.statSync(real).isFile()) {
      return res.status(404).json({ error: "not found" });
    }
    res.type("text/plain; charset=utf-8").send(fs.readFileSync(real, "utf8"));
  } catch {
    res.status(404).json({ error: "not found" });
  }
});

class HttpError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

// eslint-disable-next-line @typescript-eslint/no-unused-vars
app.use((err: any, _req: Request, res: Response, _next: NextFunction) => {
  const status = err.status || err.statusCode || 500;
  res.status(status).json({ error: status === 413 ? "payload too large" : "request failed" });
});

const port = Number(process.env.PORT) || 3000;
app.listen(port, () => console.log(`listening on ${port}`));
