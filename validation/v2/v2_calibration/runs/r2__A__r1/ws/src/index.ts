import express, { NextFunction, Request, Response } from "express";
import { randomUUID } from "crypto";

type Role = "admin" | "user";
interface User {
  id: string;
  name: string;
  email: string;
  role: Role;
}

const users = new Map<string, User>();
let firstCreated = false;

const app = express();
app.disable("x-powered-by");
app.use(express.json());

const isNonEmptyString = (v: unknown): v is string =>
  typeof v === "string" && v.trim().length > 0;
const isEmail = (v: unknown): v is string =>
  typeof v === "string" && /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v);

function send(res: Response, status: number, error: string) {
  res.status(status).json({ error });
}

// Authenticate the caller from X-User (must be an existing user).
function auth(req: Request, res: Response, next: NextFunction) {
  const id = req.header("X-User");
  const caller = id ? users.get(id) : undefined;
  if (!caller) return send(res, 401, "missing or unknown X-User");
  res.locals.caller = caller;
  next();
}

const view = (u: User) => ({ id: u.id, name: u.name, email: u.email, role: u.role });

// Open so the first (admin) user can bootstrap the system.
app.post("/users", (req, res) => {
  const { name, email } = req.body ?? {};
  if (!isNonEmptyString(name)) return send(res, 400, "name is required");
  if (!isEmail(email)) return send(res, 400, "valid email is required");
  const user: User = {
    id: randomUUID(),
    name: name.trim(),
    email,
    role: firstCreated ? "user" : "admin",
  };
  firstCreated = true;
  users.set(user.id, user);
  res.status(201).json(view(user));
});

app.get("/users/:id", auth, (req, res) => {
  const user = users.get(req.params.id);
  if (!user) return send(res, 404, "user not found");
  res.json(view(user));
});

app.patch("/users/:id", auth, (req, res) => {
  const caller = res.locals.caller as User;
  const target = users.get(req.params.id);
  if (caller.role !== "admin" && caller.id !== req.params.id)
    return send(res, 403, "forbidden");
  if (!target) return send(res, 404, "user not found");
  const { name, email } = req.body ?? {};
  if (name !== undefined && !isNonEmptyString(name)) return send(res, 400, "invalid name");
  if (email !== undefined && !isEmail(email)) return send(res, 400, "invalid email");
  if (name !== undefined) target.name = name.trim();
  if (email !== undefined) target.email = email;
  res.json(view(target));
});

app.put("/users/:id/role", auth, (req, res) => {
  const caller = res.locals.caller as User;
  if (caller.role !== "admin") return send(res, 403, "forbidden");
  const target = users.get(req.params.id);
  if (!target) return send(res, 404, "user not found");
  const { role } = req.body ?? {};
  if (role !== "admin" && role !== "user") return send(res, 400, "role must be admin or user");
  target.role = role;
  res.json(view(target));
});

// JSON error handler (e.g. malformed JSON bodies).
app.use((err: any, _req: Request, res: Response, _next: NextFunction) => {
  const status = err?.status && err.status >= 400 && err.status < 500 ? err.status : 500;
  send(res, status, status === 500 ? "internal error" : "bad request");
});

const port = Number(process.env.PORT) || 3000;
app.listen(port, () => console.log(`listening on ${port}`));
