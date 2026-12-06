// Imports go one way: server -> app -> routes -> services/data -> types.
import express, { Express } from "express";
import helmet from "helmet";
import { ImageStore } from "./data/imageStore";
import { errorHandler } from "./routes/errors";
import { filesRouter } from "./routes/files";
import { uploadRouter } from "./routes/upload";

export function createApp(uploadDirectory: string): Express {
  const store = new ImageStore(uploadDirectory);
  const app = express();
  app.use(helmet());
  app.use(uploadRouter(store));
  app.use(filesRouter(store));
  app.use((_req, res) => {
    res.status(404).json({ error: "not found" });
  });
  app.use(errorHandler);
  return app;
}
