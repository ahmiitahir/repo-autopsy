import express, { ErrorRequestHandler, Express } from "express";
import multer from "multer";
import { fileRoutes } from "./routes/files";
import { FileStore } from "./services/fileStore";

function clientError(err: unknown): { status: number; message: string } | null {
  if (err instanceof multer.MulterError) {
    return err.code === "LIMIT_FILE_SIZE"
      ? { status: 413, message: "file exceeds 1 MB" }
      : { status: 400, message: "expected a single file in field 'file'" };
  }
  // The multipart parser throws plain Errors for malformed or truncated bodies.
  if (err instanceof Error && /multipart|unexpected end of form|boundary/i.test(err.message)) {
    return { status: 400, message: "malformed multipart body" };
  }
  return null;
}

const handleError: ErrorRequestHandler = (err, _req, res, next) => {
  if (res.headersSent) {
    next(err);
    return;
  }
  const known = clientError(err);
  if (!known) console.error("request failed", { error: err });
  res.status(known?.status ?? 500).json({ error: known?.message ?? "internal error" });
};

export function createApp(uploadDir: string): Express {
  const app = express();
  app.disable("x-powered-by");
  app.use(fileRoutes(new FileStore(uploadDir)));
  app.use((_req, res) => {
    res.status(404).json({ error: "not found" });
  });
  app.use(handleError);
  return app;
}
