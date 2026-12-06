import express, { ErrorRequestHandler } from "express";
import multer from "multer";
import { randomUUID } from "crypto";
import { mkdirSync } from "fs";
import { writeFile } from "fs/promises";
import path from "path";

const MAX_BYTES = 1024 * 1024;
const UPLOAD_DIR = path.join(__dirname, "..", "uploads");

const PNG_SIGNATURE = Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]);
const JPEG_SIGNATURE = Buffer.from([0xff, 0xd8, 0xff]);

// The type is taken from the file's leading bytes; the client's name and MIME type are not trusted.
function detectType(data: Buffer): "image/png" | "image/jpeg" | null {
  if (data.subarray(0, PNG_SIGNATURE.length).equals(PNG_SIGNATURE)) return "image/png";
  if (data.subarray(0, JPEG_SIGNATURE.length).equals(JPEG_SIGNATURE)) return "image/jpeg";
  return null;
}

export function createApp() {
  mkdirSync(UPLOAD_DIR, { recursive: true });
  const files = new Map<string, { path: string; type: string }>();
  const app = express();
  app.disable("x-powered-by");

  const upload = multer({
    storage: multer.memoryStorage(),
    limits: { fileSize: MAX_BYTES, files: 1, fields: 10, parts: 11 },
  });

  app.post("/upload", upload.single("file"), async (req, res, next) => {
    try {
      const file = req.file;
      if (!file) {
        return res.status(400).json({ error: "multipart/form-data with a 'file' field is required" });
      }
      const type = detectType(file.buffer);
      if (!type) {
        return res.status(415).json({ error: "only PNG and JPEG images are accepted" });
      }
      const id = randomUUID();
      // The stored name is generated here, so client input never reaches the file system path.
      const stored = path.join(UPLOAD_DIR, id + (type === "image/png" ? ".png" : ".jpg"));
      await writeFile(stored, file.buffer, { flag: "wx" });
      files.set(id, { path: stored, type });
      res.status(201).json({ id, filename: file.originalname });
    } catch (err) {
      next(err);
    }
  });

  app.get("/files/:id", (req, res, next) => {
    const file = files.get(req.params.id);
    if (!file) return res.status(404).json({ error: "file not found" });
    res.set("X-Content-Type-Options", "nosniff");
    res.type(file.type);
    // dotfiles: "allow" keeps this working if the project sits under a dot-directory.
    res.sendFile(file.path, { dotfiles: "allow" }, (err) => {
      if (err) next(err);
    });
  });

  app.use((_req, res) => {
    res.status(404).json({ error: "not found" });
  });

  const onError: ErrorRequestHandler = (err, req, res, next) => {
    if (res.headersSent) return next(err);
    if (err instanceof multer.MulterError) {
      const status = err.code.startsWith("LIMIT_") && err.code !== "LIMIT_UNEXPECTED_FILE" ? 413 : 400;
      return res.status(status).json({ error: err.message });
    }
    // Errors from the multipart parser mean the request body was malformed.
    if (/multipart|unexpected end of form|malformed/i.test(err?.message ?? "")) {
      return res.status(400).json({ error: "malformed multipart body" });
    }
    console.error(err);
    res.status(500).json({ error: "internal server error" });
  };
  app.use(onError);

  return app;
}
