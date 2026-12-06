import type { ErrorRequestHandler } from "express";
import { MulterError } from "multer";

function clientError(err: unknown): { status: number; error: string } | undefined {
  if (err instanceof MulterError) {
    return err.code === "LIMIT_FILE_SIZE"
      ? { status: 413, error: "file exceeds 1 MB" }
      : { status: 400, error: "send exactly one file in field 'file'" };
  }
  // The multipart parser throws plain errors for malformed or truncated bodies.
  if (err instanceof Error && /multipart|boundary|unexpected end of form/i.test(err.message)) {
    return { status: 400, error: "malformed multipart body" };
  }
  return undefined;
}

export const errorHandler: ErrorRequestHandler = (err, _req, res, next) => {
  if (res.headersSent) {
    next(err);
    return;
  }
  const known = clientError(err);
  if (!known) console.error("request failed", { err });
  const { status, error } = known ?? { status: 500, error: "internal server error" };
  res.status(status).json({ error });
};
