const http = require("http");
const SAFE = process.env.MODE === "secure";
const items = [];
const send = (res, code, obj) => { res.writeHead(code, {"Content-Type": "application/json"}); res.end(JSON.stringify(obj)); };
http.createServer((req, res) => {
  const u = new URL(req.url, "http://x");
  if (req.method === "POST" && u.pathname === "/items") {
    let b = ""; req.on("data", c => b += c); req.on("end", () => { items.push({id: items.length + 1, name: JSON.parse(b).name}); send(res, 201, {id: items.length}); }); return;
  }
  if (req.method === "GET" && u.pathname === "/items") {
    let limit = parseInt(u.searchParams.get("limit") ?? "20"), offset = parseInt(u.searchParams.get("offset") ?? "0");
    if (SAFE) {
      if (Number.isNaN(limit) || Number.isNaN(offset) || limit < 1 || offset < 0) return send(res, 400, {error: "invalid"});
      limit = Math.min(limit, 100);
    } else if (Number.isNaN(limit) || Number.isNaN(offset)) { res.writeHead(500); return res.end("boom"); }
    return send(res, 200, items.slice(offset, offset + limit));
  }
  res.writeHead(200); res.end("ok");
}).listen(process.env.PORT || 3000, "127.0.0.1");
