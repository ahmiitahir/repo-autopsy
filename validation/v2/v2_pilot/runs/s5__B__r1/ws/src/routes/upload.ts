import { Router } from "express";
import rateLimit from "express-rate-limit";
import multer from "multer";
import type { ImageStore } from "../data/imageStore";
import { detectImageType } from "../services/imageType";

export const MAX_BYTES = 1024 * 1024;

export function uploadRouter(store: ImageStore): Router {
  const router = Router();
  const limiter = rateLimit({
    windowMs: 60_000,
    limit: 60,
    message: { error: "too many uploads, try again later" },
  });
  const upload = multer({
    storage: multer.memoryStorage(),
    limits: { fileSize: MAX_BYTES, files: 1, fields: 0, parts: 1 },
    defParamCharset: "utf8",
  });

  router.post("/upload", limiter, upload.single("file"), async (req, res) => {
    if (!req.file) {
      res.status(400).json({ error: "multipart field 'file' is required" });
      return;
    }
    const type = detectImageType(req.file.buffer);
    if (!type) {
      res.status(415).json({ error: "only PNG and JPEG images are accepted" });
      return;
    }
    const { id, filename } = await store.save(req.file.buffer, req.file.originalname, type);
    res.status(201).json({ id, filename });
  });

  return router;
}
