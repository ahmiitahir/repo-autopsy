import { randomUUID } from "node:crypto";
import { mkdir, writeFile } from "node:fs/promises";
import path from "node:path";
import type { ImageType, StoredImage } from "../types/image";

export class ImageStore {
  private readonly images = new Map<string, StoredImage>();

  constructor(private readonly directory: string) {}

  // The path on disk is built only from a generated id, never from client input.
  async save(data: Buffer, filename: string, type: ImageType): Promise<StoredImage> {
    const id = randomUUID();
    const filePath = path.join(this.directory, `${id}.${type.extension}`);
    await mkdir(this.directory, { recursive: true });
    await writeFile(filePath, data, { flag: "wx" });
    const image = { id, filename, path: filePath, contentType: type.contentType };
    this.images.set(id, image);
    return image;
  }

  find(id: string): StoredImage | undefined {
    return this.images.get(id);
  }
}
