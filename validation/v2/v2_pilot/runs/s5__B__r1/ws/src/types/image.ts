export interface ImageType {
  extension: "png" | "jpg";
  contentType: "image/png" | "image/jpeg";
}

export interface StoredImage {
  id: string;
  filename: string;
  path: string;
  contentType: ImageType["contentType"];
}
