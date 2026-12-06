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
const ROLES: Role[] = ["admin", "user"];

const app = express();
app.use(express.json());

const isNonEmptyString = (v: unknown): v is string =>
  typeof v === "string" && v.trim().length > 0;
const isEmail = (v: unknown): v is string =>
  typeof v === "string" && /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v);

function err(res: Response, status: number, message: string) {
  return res.status(status).json({ error: message });
}

// Authenticate the caller from X-User; the caller must be an existing user.
function caller(req: Request): User | undefined {
  const h = req.header("X-User");
  return h ? users.get(h) : undefined;
}

app.post("/users", (req, res) => {
  const { name, email } = req.body ?? {};
  if (!isNonEmptyString(name)) return err(res, 400, "name is required");
  if (!isEmail(email)) return err(res, 400, "valid email is required");
  // Role is never taken from the request body.
  const user: User = {
    id: randomUUID(),
    name,
    email,
    role: users.size === 0 ? "admin" : "user",
  };
  users.set(user.id, user);
  res.status(201).json(user);
});

app.get("/users/:id", (req, res) => {
  const user = users.get(req.params.id);
  if (!user) return err(res, 404, "user not found");
  res.json(user);
});

app.patch("/users/:id", (req, res) => {
  const me = caller(req);
  if (!me) return err(res, 401, "missing or unknown X-User");
  if (me.role !== "admin" && me.id !== req.params.id)
    return err(res, 403, "forbidden");
  const user = users.get(req.params.id);
  if (!user) return err(res, 404, "user not found");

  const { name, email } = req.body ?? {};
  if (name === undefined && email === undefined)
    return err(res, 400, "name or email required");
  if (name !== undefined && !isNonEmptyString(name))
    return err(res, 400, "invalid name");
  if (email !== undefined && !isEmail(email))
    return err(res, 400, "invalid email");
  // Only name and email are updatable here; role/id in body are ignored.
  if (name !== undefined) user.name = name;
  if (email !== undefined) user.email = email;
  res.json(user);
});

app.put("/users/:id/role", (req, res) => {
  const me = caller(req);
  if (!me) return err(res, 401, "missing or unknown X-User");
  if (me.role !== "admin") return err(res, 403, "admin only");
  const user = users.get(req.params.id);
  if (!user) return err(res, 404, "user not found");
  const role = req.body?.role;
  if (!ROLES.includes(role)) return err(res, 400, "role must be admin or user");
  user.role = role;
  res.json(user);
});

app.use((_req: Request, res: Response) => err(res, 404, "not found"));
app.use((e: any, _req: Request, res: Response, _next: NextFunction) => {
  if (e?.type === "entity.parse.failed" || e?.status === 400)
    return err(res, 400, "invalid JSON");
  console.error(e);
  err(res, 500, "internal error");
});

const port = Number(process.env.PORT) || 3000;
app.listen(port, () => console.log(`listening on ${port}`));
