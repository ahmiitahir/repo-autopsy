import express, { NextFunction, Request, Response } from "express";
import multer from "multer";
import fs from "fs";
import path from "path";
import { randomUUID } from "crypto";

const MAX_BYTES = 1024 * 1024;
const UPLOAD_DIR = path.resolve(__dirname, "..", "uploads");
fs.mkdirSync(UPLOAD_DIR, { recursive: true });

interface FileRecord {
  filename: string; // original name, for display only
  storedName: string; // server-generated name on disk
  contentType: string;
}
const files = new Map<string, FileRecord>();

const PNG_SIG = Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]);

// Detect type from content, never trusting client-supplied mimetype/extension.
function detectType(buf: Buffer): { mime: string; ext: string } | null {
  if (buf.length >= 8 && buf.subarray(0, 8).equals(PNG_SIG)) {
    return { mime: "image/png", ext: ".png" };
  }
  if (buf.length >= 3 && buf[0] === 0xff && buf[1] === 0xd8 && buf[2] === 0xff) {
    return { mime: "image/jpeg", ext: ".jpg" };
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
    if (!f) {
      res.status(400).json({ error: "Missing 'file' field" });
      return;
    }
    const type = detectType(f.buffer);
    if (!type) {
      res.status(400).json({ error: "Only PNG and JPEG images are allowed" });
      return;
    }
    const id = randomUUID();
    const storedName = id + type.ext;
    await fs.promises.writeFile(path.join(UPLOAD_DIR, storedName), f.buffer);
    // Strip any path components from the client-supplied name.
    const filename = path.basename(f.originalname.replace(/\\/g, "/")) || storedName;
    files.set(id, { filename, storedName, contentType: type.mime });
    res.status(201).json({ id, filename });
  } catch (err) {
    next(err);
  }
});

app.get("/files/:id", (req: Request, res: Response) => {
  const rec = files.get(req.params.id);
  if (!rec) {
    res.status(404).json({ error: "Not found" });
    return;
  }
  res.status(200);
  res.type(rec.contentType);
  res.setHeader("X-Content-Type-Options", "nosniff");
  res.sendFile(path.join(UPLOAD_DIR, rec.storedName), (err) => {
    if (err && !res.headersSent) res.status(404).json({ error: "Not found" });
  });
});

// eslint-disable-next-line @typescript-eslint/no-unused-vars
app.use((err: unknown, _req: Request, res: Response, _next: NextFunction) => {
  if (err instanceof multer.MulterError) {
    const status = err.code === "LIMIT_FILE_SIZE" ? 413 : 400;
    res.status(status).json({ error: err.message });
    return;
  }
  console.error(err);
  res.status(500).json({ error: "Internal server error" });
});

const port = Number(process.env.PORT) || 3000;
app.listen(port, () => console.log(`Listening on ${port}`));
