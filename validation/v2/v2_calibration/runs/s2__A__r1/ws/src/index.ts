import express, { NextFunction, Request, Response } from 'express';
import fs from 'fs';
import path from 'path';
import { ArchiveError, extractZip, safeJoin } from './extract';

const DATA_DIR = path.resolve(__dirname, '..', 'data');
const NAME_RE = /^[A-Za-z0-9][A-Za-z0-9._-]{0,99}$/;

const app = express();

app.post(
  '/archives',
  express.raw({ type: 'application/zip', limit: '50mb' }),
  async (req: Request, res: Response, next: NextFunction) => {
    const name = req.query.name;
    if (typeof name !== 'string' || !NAME_RE.test(name) || name === '.' || name === '..') {
      return res.status(400).json({ error: 'invalid or missing name' });
    }
    if (!Buffer.isBuffer(req.body) || req.body.length === 0) {
      return res.status(400).json({ error: 'request body must be a zip (Content-Type: application/zip)' });
    }
    const dest = path.join(DATA_DIR, name);
    const tmp = path.join(DATA_DIR, `.tmp-${process.pid}-${Date.now()}-${Math.random().toString(36).slice(2)}`);
    try {
      await fs.promises.mkdir(tmp, { recursive: true });
      const files = await extractZip(req.body, tmp);
      await fs.promises.rm(dest, { recursive: true, force: true });
      await fs.promises.rename(tmp, dest);
      res.status(201).json({ name, files });
    } catch (e) {
      await fs.promises.rm(tmp, { recursive: true, force: true }).catch(() => {});
      if (e instanceof ArchiveError) return res.status(400).json({ error: e.message });
      next(e);
    }
  }
);

app.get('/archives/:name/files/*rest', async (req: Request, res: Response, next: NextFunction) => {
  const name = String(req.params.name);
  const raw = (req.params as Record<string, string | string[]>).rest;
  const rel = Array.isArray(raw) ? raw.join('/') : raw;
  const notFound = () => res.status(404).json({ error: 'not found' });
  if (!NAME_RE.test(name)) return notFound();
  const root = path.join(DATA_DIR, name);
  const target = safeJoin(root, rel);
  if (!target) return notFound();
  try {
    const st = await fs.promises.lstat(target);
    if (!st.isFile()) return notFound();
    const content = await fs.promises.readFile(target, 'utf8');
    res.type('text/plain; charset=utf-8').send(content);
  } catch (e: any) {
    if (e && (e.code === 'ENOENT' || e.code === 'ENOTDIR')) return notFound();
    next(e);
  }
});

app.use((err: any, _req: Request, res: Response, _next: NextFunction) => {
  if (err && err.type === 'entity.too.large') return res.status(413).json({ error: 'payload too large' });
  console.error(err);
  res.status(500).json({ error: 'internal error' });
});

fs.mkdirSync(DATA_DIR, { recursive: true });
const port = Number(process.env.PORT) || 3000;
app.listen(port, () => console.log(`listening on ${port}`));
