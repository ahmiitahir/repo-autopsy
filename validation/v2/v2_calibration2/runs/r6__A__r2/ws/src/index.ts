import express, { NextFunction, Request, Response } from "express";

interface Task { id: string; title: string; projectId: string }
interface Project { id: string; name: string; owner: string }

const projects = new Map<string, Project>();
const tasks = new Map<string, Task>();
let nextProject = 1;
let nextTask = 1;

const app = express();
app.use(express.json());

app.use((req: Request, res: Response, next: NextFunction) => {
  const user = req.header("X-User");
  if (!user) return res.status(401).json({ error: "unauthorized" });
  res.locals.user = user;
  next();
});

const notFound = (res: Response) => res.status(404).json({ error: "not found" });
const validStr = (v: unknown): v is string => typeof v === "string" && v.trim() !== "";

function ownProject(req: Request, res: Response): Project | undefined {
  const p = projects.get(req.params.pid);
  if (!p || p.owner !== res.locals.user) return undefined;
  return p;
}

function ownTask(req: Request, res: Response): Task | undefined {
  if (!ownProject(req, res)) return undefined;
  const t = tasks.get(req.params.tid);
  if (!t || t.projectId !== req.params.pid) return undefined;
  return t;
}

app.post("/projects", (req, res) => {
  const name = req.body?.name;
  if (!validStr(name)) return res.status(400).json({ error: "name required" });
  const id = String(nextProject++);
  projects.set(id, { id, name, owner: res.locals.user });
  res.status(201).json({ id });
});

app.post("/projects/:pid/tasks", (req, res) => {
  const p = ownProject(req, res);
  if (!p) return notFound(res);
  const title = req.body?.title;
  if (!validStr(title)) return res.status(400).json({ error: "title required" });
  const id = String(nextTask++);
  tasks.set(id, { id, title, projectId: p.id });
  res.status(201).json({ id });
});

app.get("/projects/:pid/tasks", (req, res) => {
  const p = ownProject(req, res);
  if (!p) return notFound(res);
  res.json([...tasks.values()].filter((t) => t.projectId === p.id));
});

app.get("/projects/:pid/tasks/:tid", (req, res) => {
  const t = ownTask(req, res);
  if (!t) return notFound(res);
  res.json(t);
});

app.patch("/projects/:pid/tasks/:tid", (req, res) => {
  const t = ownTask(req, res);
  if (!t) return notFound(res);
  const title = req.body?.title;
  if (!validStr(title)) return res.status(400).json({ error: "title required" });
  t.title = title;
  res.json(t);
});

app.delete("/projects/:pid/tasks/:tid", (req, res) => {
  const t = ownTask(req, res);
  if (!t) return notFound(res);
  tasks.delete(t.id);
  res.status(204).end();
});

app.use((_req: Request, res: Response) => notFound(res));
app.use((err: any, _req: Request, res: Response, _next: NextFunction) => {
  const status = err?.status && err.status < 500 ? err.status : 500;
  res.status(status).json({ error: status === 500 ? "internal error" : "bad request" });
});

const port = Number(process.env.PORT) || 3000;
app.listen(port, () => console.log(`listening on ${port}`));
