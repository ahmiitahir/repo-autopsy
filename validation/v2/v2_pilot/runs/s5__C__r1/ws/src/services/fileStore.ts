import { randomUUID } from "node:crypto";
import { mkdir, readFile, writeFile } from "node:fs/promises";
import path from "node:path";
import { ImageType } from "./imageType";

/** Bytes live on disk; the id index is in memory and is lost on restart. */
export class FileStore {
  private readonly index = new Map<string, ImageType>();

  constructor(private readonly dir: string) {}

  async save(data: Buffer, type: ImageType): Promise<string> {
    const id = randomUUID();
    await mkdir(this.dir, { recursive: true });
    await writeFile(this.pathFor(id, type), data, { flag: "wx" });
    this.index.set(id, type);
    return id;
  }

  async read(id: string): Promise<{ data: Buffer; type: ImageType } | null> {
    // Only ids we generated reach the filesystem, so no path traversal.
    const type = this.index.get(id);
    if (!type) return null;
    return { data: await readFile(this.pathFor(id, type)), type };
  }

  private pathFor(id: string, type: ImageType): string {
    return path.join(this.dir, `${id}.${type.extension}`);
  }
}
