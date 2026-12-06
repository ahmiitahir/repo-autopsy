import express, { NextFunction, Request, Response } from "express";
import crypto from "crypto";

const app = express();
app.use(express.json());

interface User {
  salt: Buffer;
  hash: Buffer;
}

const users = new Map<string, User>();
const tokens = new Map<string, string>(); // token -> username

function hashPassword(password: string, salt: Buffer): Buffer {
  return crypto.scryptSync(password, salt, 64);
}

function readCreds(req: Request): { username: string; password: string } | null {
  const body = req.body;
  if (!body || typeof body !== "object") return null;
  const { username, password } = body as Record<string, unknown>;
  if (typeof username !== "string" || typeof password !== "string") return null;
  if (!username || !password) return null;
  return { username, password };
}

app.post("/register", (req: Request, res: Response) => {
  const creds = readCreds(req);
  if (!creds) return res.status(400).json({ error: "username and password required" });
  if (users.has(creds.username)) return res.status(409).json({ error: "username taken" });
  const salt = crypto.randomBytes(16);
  users.set(creds.username, { salt, hash: hashPassword(creds.password, salt) });
  return res.status(201).json({ username: creds.username });
});

app.post("/login", (req: Request, res: Response) => {
  const creds = readCreds(req);
  if (!creds) return res.status(401).json({ error: "invalid credentials" });
  const user = users.get(creds.username);
  // Always hash to keep timing similar for unknown users.
  const salt = user ? user.salt : Buffer.alloc(16);
  const candidate = hashPassword(creds.password, salt);
  if (!user || !crypto.timingSafeEqual(candidate, user.hash)) {
    return res.status(401).json({ error: "invalid credentials" });
  }
  const token = crypto.randomBytes(32).toString("hex");
  tokens.set(token, creds.username);
  return res.status(200).json({ token });
});

app.get("/me", (req: Request, res: Response) => {
  const m = /^Bearer (.+)$/.exec(req.header("authorization") ?? "");
  const username = m ? tokens.get(m[1]) : undefined;
  if (!username) return res.status(401).json({ error: "unauthorized" });
  return res.status(200).json({ username });
});

// JSON parse errors and other failures
app.use((err: any, _req: Request, res: Response, _next: NextFunction) => {
  const status = err && err.status >= 400 && err.status < 500 ? err.status : 500;
  res.status(status).json({ error: status === 500 ? "internal error" : "bad request" });
});

const port = Number(process.env.PORT) || 3000;
app.listen(port, () => console.log(`listening on ${port}`));
