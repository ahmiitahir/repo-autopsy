import path from "node:path";
import { createApp } from "./app";

const port = Number(process.env.PORT || 3000);
const app = createApp(path.resolve(__dirname, "..", "uploads"));

app.listen(port, (error?: Error) => {
  if (error) throw error;
  console.log("listening", { port });
});
