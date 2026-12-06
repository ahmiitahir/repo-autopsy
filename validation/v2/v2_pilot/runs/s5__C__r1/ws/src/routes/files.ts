import { Router } from "express";
import multer from "multer";
import { FileStore } from "../services/fileStore";
import { detectImageType } from "../services/imageType";

export const MAX_BYTES = 1024 * 1024;

export function fileRoutes(store: FileStore): Router {
  const router = Router();
  const upload = multer({
    storage: multer.memoryStorage(),
    limits: { fileSize: MAX_BYTES, files: 1, fields: 10, parts: 11 },
    defParamCharset: "utf8",
  });

  router.post("/upload", upload.single("file"), async (req, res) => {
    const file = req.file;
    if (!file) {
      res.status(400).json({ error: "multipart field 'file' is required" });
      return;
    }
    // Check the bytes: the client's filename and Content-Type can be anything.
    const type = detectImageType(file.buffer);
    if (!type) {
      res.status(415).json({ error: "only PNG and JPEG images are accepted" });
      return;
    }
    const id = await store.save(file.buffer, type);
    res.status(201).json({ id, filename: file.originalname });
  });

  router.get("/files/:id", async (req, res) => {
    const stored = await store.read(req.params.id);
    if (!stored) {
      res.status(404).json({ error: "file not found" });
      return;
    }
    res.set("X-Content-Type-Options", "nosniff").type(stored.type.mime).send(stored.data);
  });

  return router;
}
