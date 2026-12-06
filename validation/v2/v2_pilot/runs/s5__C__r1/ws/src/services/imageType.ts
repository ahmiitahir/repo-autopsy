export interface ImageType {
  mime: "image/png" | "image/jpeg";
  extension: "png" | "jpg";
}

const SIGNATURES: { bytes: Buffer; type: ImageType }[] = [
  {
    bytes: Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]),
    type: { mime: "image/png", extension: "png" },
  },
  { bytes: Buffer.from([0xff, 0xd8, 0xff]), type: { mime: "image/jpeg", extension: "jpg" } },
];

/** Identifies PNG or JPEG by leading signature; does not decode the whole image. */
export function detectImageType(data: Buffer): ImageType | null {
  const match = SIGNATURES.find(({ bytes }) => data.subarray(0, bytes.length).equals(bytes));
  return match?.type ?? null;
}
