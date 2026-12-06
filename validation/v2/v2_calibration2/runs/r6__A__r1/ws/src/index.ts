import express, { Request, Response, NextFunction } from "express";

interface Task { id: number; title: string }
interface Project { id: number; name: string; owner: string; tasks: Map<number, Task> }

const projects = new Map<number, Project>();
let nextProjectId = 1;
let nextTaskId = 1;

const app = express();
app.use(express.json());

app.use((req: Request, res: Response, next: NextFunction) => {
  const user = req.header("X-User");
  if (!user) return res.status(401).json({ error: "unauthorized" });
  (req as any).user = user;
  next();
});

const notFound = (res: Response) => res.status(404).json({ error: "not found" });
const badRequest = (res: Response) => res.status(400).json({ error: "bad request" });
const validStr = (v: unknown): v is string => typeof v === "string" && v.trim().length > 0;

function getProject(req: Request): Project | undefined {
  if (!/^\d+$/.test(req.params.pid)) return undefined;
  const p = projects.get(Number(req.params.pid));
  return p && p.owner === (req as any).user ? p : undefined;
}

function getTask(req: Request, p: Project): Task | undefined {
  if (!/^\d+$/.test(req.params.tid)) return undefined;
  return p.tasks.get(Number(req.params.tid));
}

app.post("/projects", (req, res) => {
  const name = req.body?.name;
  if (!validStr(name)) return badRequest(res);
  const id = nextProjectId++;
  projects.set(id, { id, name, owner: (req as any).user, tasks: new Map() });
  res.status(201).json({ id });
});

app.post("/projects/:pid/tasks", (req, res) => {
  const p = getProject(req);
  if (!p) return notFound(res);
  const title = req.body?.title;
  if (!validStr(title)) return badRequest(res);
  const id = nextTaskId++;
  p.tasks.set(id, { id, title });
  res.status(201).json({ id });
});

app.get("/projects/:pid/tasks", (req, res) => {
  const p = getProject(req);
  if (!p) return notFound(res);
  res.json([...p.tasks.values()]);
});

app.get("/projects/:pid/tasks/:tid", (req, res) => {
  const p = getProject(req);
  const t = p && getTask(req, p);
  if (!t) return notFound(res);
  res.json(t);
});

app.patch("/projects/:pid/tasks/:tid", (req, res) => {
  const p = getProject(req);
  const t = p && getTask(req, p);
  if (!t) return notFound(res);
  const title = req.body?.title;
  if (!validStr(title)) return badRequest(res);
  t.title = title;
  res.json(t);
});

app.delete("/projects/:pid/tasks/:tid", (req, res) => {
  const p = getProject(req);
  const t = p && getTask(req, p);
  if (!p || !t) return notFound(res);
  p.tasks.delete(t.id);
  res.status(204).end();
});

app.use((_req, res) => notFound(res));
app.use((err: any, _req: Request, res: Response, _next: NextFunction) => {
  if (err?.type === "entity.parse.failed") return badRequest(res);
  res.status(500).json({ error: "internal error" });
});

const port = Number(process.env.PORT) || 3000;
app.listen(port, () => console.log(`listening on ${port}`));
