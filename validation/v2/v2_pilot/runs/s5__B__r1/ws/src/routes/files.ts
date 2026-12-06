import { Router } from "express";
import { readFile } from "node:fs/promises";
import type { ImageStore } from "../data/imageStore";

export function filesRouter(store: ImageStore): Router {
  const router = Router();

  router.get("/files/:id", async (req, res) => {
    const image = store.find(req.params.id);
    if (!image) {
      res.status(404).json({ error: "file not found" });
      return;
    }
    const data = await readFile(image.path);
    res.status(200).type(image.contentType).send(data);
  });

  return router;
}
