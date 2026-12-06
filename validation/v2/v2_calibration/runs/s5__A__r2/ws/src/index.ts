import express, { NextFunction, Request, Response } from "express";
import multer from "multer";
import { randomUUID } from "crypto";
import fs from "fs";
import path from "path";

const MAX_BYTES = 1024 * 1024;
const UPLOAD_DIR = path.resolve(__dirname, "..", "uploads");
fs.mkdirSync(UPLOAD_DIR, { recursive: true });

interface FileRecord {
  id: string;
  filename: string; // original name (metadata only, never used as a path)
  mime: string;
  path: string;
}
const files = new Map<string, FileRecord>();

// Determine the real type from magic bytes, not client-supplied headers.
function detectType(buf: Buffer): { mime: string; ext: string } | null {
  if (
    buf.length >= 8 &&
    buf.subarray(0, 8).equals(Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]))
  ) {
    return { mime: "image/png", ext: "png" };
  }
  if (buf.length >= 3 && buf[0] === 0xff && buf[1] === 0xd8 && buf[2] === 0xff) {
    return { mime: "image/jpeg", ext: "jpg" };
  }
  return null;
}

const upload = multer({
  storage: multer.memoryStorage(),
  limits: { fileSize: MAX_BYTES, files: 1 },
});

const app = express();
app.disable("x-powered-by");

app.post("/upload", upload.single("file"), async (req: Request, res: Response, next: NextFunction) => {
  try {
    const f = req.file;
    if (!f) return res.status(400).json({ error: "Missing 'file' field" });
    const type = detectType(f.buffer);
    if (!type) return res.status(415).json({ error: "Only PNG and JPEG images are allowed" });

    const id = randomUUID();
    const filePath = path.join(UPLOAD_DIR, `${id}.${type.ext}`);
    await fs.promises.writeFile(filePath, f.buffer);
    const filename = path.basename(f.originalname.replace(/\\/g, "/"));
    files.set(id, { id, filename, mime: type.mime, path: filePath });
    res.status(201).json({ id, filename });
  } catch (e) {
    next(e);
  }
});

app.get("/files/:id", (req: Request, res: Response) => {
  const rec = files.get(req.params.id);
  if (!rec) return res.status(404).json({ error: "Not found" });
  res.status(200);
  res.set({
    "Content-Type": rec.mime,
    "X-Content-Type-Options": "nosniff",
    "Content-Security-Policy": "default-src 'none'",
  });
  fs.createReadStream(rec.path)
    .on("error", () => res.destroyed || res.status(404).json({ error: "Not found" }))
    .pipe(res);
});

app.use((err: any, _req: Request, res: Response, _next: NextFunction) => {
  if (err instanceof multer.MulterError) {
    const status = err.code === "LIMIT_FILE_SIZE" ? 413 : 400;
    return res.status(status).json({ error: err.message });
  }
  console.error(err);
  res.status(500).json({ error: "Internal server error" });
});

const port = Number(process.env.PORT) || 3000;
app.listen(port, () => console.log(`Listening on ${port}`));
