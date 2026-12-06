import { parentPort, workerData } from "worker_threads";

const { pattern, titles } = workerData as { pattern: string; titles: string[] };
const re = new RegExp(pattern, "i");
parentPort!.postMessage(titles.map((t) => re.test(t)));
