import type { ImageType } from "../types/image";

const SIGNATURES: Array<ImageType & { magic: Buffer }> = [
  {
    extension: "png",
    contentType: "image/png",
    magic: Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]),
  },
  { extension: "jpg", contentType: "image/jpeg", magic: Buffer.from([0xff, 0xd8, 0xff]) },
];

/** Identifies the type from the file's leading bytes; the client's claims are ignored. */
export function detectImageType(data: Buffer): ImageType | undefined {
  return SIGNATURES.find(({ magic }) => data.subarray(0, magic.length).equals(magic));
}
