// Layers (imports go one way): server -> app -> routes -> services
import path from "node:path";
import { createApp } from "./app";

const port = Number(process.env.PORT || 3000);
const uploadDir = path.resolve(__dirname, "..", "uploads");

createApp(uploadDir).listen(port, () => {
  console.log("listening", { port });
});
