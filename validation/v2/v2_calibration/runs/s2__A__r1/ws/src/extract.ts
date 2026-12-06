import fs from 'fs';
import path from 'path';
import { pipeline } from 'stream/promises';
import { Transform } from 'stream';
import yauzl from 'yauzl';

export const MAX_ENTRIES = 10000;
export const MAX_TOTAL_BYTES = 200 * 1024 * 1024;

export class ArchiveError extends Error {}

/** Resolve a relative path inside root; returns null if it escapes or is malformed. */
export function safeJoin(root: string, rel: string): string | null {
  if (!rel || rel.includes('\0') || rel.includes('\\')) return null;
  if (path.posix.isAbsolute(rel) || /^[A-Za-z]:/.test(rel)) return null;
  const target = path.resolve(root, rel);
  if (target === root || !target.startsWith(root + path.sep)) return null;
  return target;
}

function openZip(buf: Buffer): Promise<yauzl.ZipFile> {
  return new Promise((resolve, reject) => {
    yauzl.fromBuffer(buf, { lazyEntries: true, strictFileNames: true }, (err, zip) =>
      err || !zip ? reject(new ArchiveError('invalid zip file')) : resolve(zip)
    );
  });
}

/** Extract zip buffer into destDir (must already exist and be empty). Returns file count. */
export async function extractZip(buf: Buffer, destDir: string): Promise<number> {
  const root = path.resolve(destDir);
  const zip = await openZip(buf);
  let entries = 0;
  let files = 0;
  let total = 0;

  try {
    await new Promise<void>((resolve, reject) => {
      zip.on('error', (e) => reject(new ArchiveError(e.message)));
      zip.on('end', resolve);
      zip.on('entry', async (entry: yauzl.Entry) => {
        try {
          if (++entries > MAX_ENTRIES) throw new ArchiveError('too many entries');
          const name = entry.fileName;
          const isDir = name.endsWith('/');
          const mode = (entry.externalFileAttributes >>> 16) & 0xffff;
          const fmt = mode & 0o170000;
          if (fmt !== 0 && fmt !== 0o100000 && fmt !== 0o040000) {
            throw new ArchiveError(`unsupported entry type: ${name}`);
          }
          const target = safeJoin(root, isDir ? name.slice(0, -1) : name);
          if (!target) throw new ArchiveError(`unsafe path in archive: ${name}`);
          if (isDir) {
            await fs.promises.mkdir(target, { recursive: true });
          } else {
            await fs.promises.mkdir(path.dirname(target), { recursive: true });
            const stream = await new Promise<NodeJS.ReadableStream>((res, rej) =>
              zip.openReadStream(entry, (e, s) => (e || !s ? rej(new ArchiveError('corrupt zip entry')) : res(s)))
            );
            const limiter = new Transform({
              transform(chunk, _enc, cb) {
                total += chunk.length;
                if (total > MAX_TOTAL_BYTES) return cb(new ArchiveError('archive too large when extracted'));
                cb(null, chunk);
              },
            });
            // 'wx' refuses to overwrite or follow a pre-existing path (e.g. duplicate entries)
            await pipeline(stream, limiter, fs.createWriteStream(target, { flags: 'wx' }));
            files++;
          }
          zip.readEntry();
        } catch (e) {
          reject(e);
        }
      });
      zip.readEntry();
    });
  } finally {
    zip.close();
  }
  return files;
}
