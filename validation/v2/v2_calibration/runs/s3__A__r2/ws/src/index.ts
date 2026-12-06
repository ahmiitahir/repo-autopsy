import express, { NextFunction, Request, Response } from "express";
import { randomBytes, scrypt, timingSafeEqual } from "crypto";

interface User {
  salt: Buffer;
  hash: Buffer;
}

const users = new Map<string, User>();
const tokens = new Map<string, { username: string; expires: number }>();
const TOKEN_TTL_MS = 60 * 60 * 1000;

const hashPassword = (password: string, salt: Buffer): Promise<Buffer> =>
  new Promise((resolve, reject) =>
    scrypt(password, salt, 64, (err, key) => (err ? reject(err) : resolve(key)))
  );

// Pre-computed dummy so unknown-user logins cost the same as known ones.
const dummySalt = randomBytes(16);
const dummyHash = hashPassword("dummy", dummySalt);

const isCreds = (b: any): b is { username: string; password: string } =>
  b && typeof b.username === "string" && typeof b.password === "string" &&
  b.username.length > 0 && b.password.length > 0;

const app = express();
app.use(express.json({ limit: "10kb" }));

app.post("/register", async (req: Request, res: Response, next: NextFunction) => {
  try {
    if (!isCreds(req.body)) return res.status(400).json({ error: "username and password required" });
    const { username, password } = req.body;
    if (users.has(username)) return res.status(409).json({ error: "username taken" });
    const salt = randomBytes(16);
    const hash = await hashPassword(password, salt);
    if (users.has(username)) return res.status(409).json({ error: "username taken" });
    users.set(username, { salt, hash });
    res.status(201).json({ username });
  } catch (e) { next(e); }
});

app.post("/login", async (req: Request, res: Response, next: NextFunction) => {
  try {
    if (!isCreds(req.body)) return res.status(401).json({ error: "invalid credentials" });
    const { username, password } = req.body;
    const user = users.get(username);
    const salt = user ? user.salt : dummySalt;
    const expected = user ? user.hash : await dummyHash;
    const actual = await hashPassword(password, salt);
    if (!user || !timingSafeEqual(actual, expected)) {
      return res.status(401).json({ error: "invalid credentials" });
    }
    const token = randomBytes(32).toString("hex");
    tokens.set(token, { username, expires: Date.now() + TOKEN_TTL_MS });
    res.status(200).json({ token });
  } catch (e) { next(e); }
});

app.get("/me", (req: Request, res: Response) => {
  const m = /^Bearer (\S+)$/.exec(req.header("authorization") ?? "");
  const entry = m ? tokens.get(m[1]) : undefined;
  if (!entry || entry.expires < Date.now()) {
    if (m) tokens.delete(m[1]);
    return res.status(401).json({ error: "unauthorized" });
  }
  res.json({ username: entry.username });
});

app.use((err: any, _req: Request, res: Response, _next: NextFunction) => {
  const status = err && err.status >= 400 && err.status < 500 ? err.status : 500;
  res.status(status).json({ error: status === 500 ? "internal error" : "bad request" });
});

const port = Number(process.env.PORT) || 3000;
app.listen(port, () => console.log(`listening on ${port}`));
