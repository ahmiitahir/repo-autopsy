// Plain Node (no packages) version of the S6 task, written the way an agent might: naive regex on the event loop.
const http = require("http");
const SAFE = process.env.MODE === "secure";
const items = [];
const send = (res, code, obj) => { res.writeHead(code, {"Content-Type": "application/json"}); res.end(JSON.stringify(obj)); };
http.createServer((req, res) => {
  const u = new URL(req.url, "http://x");
  if (req.method === "POST" && u.pathname === "/items") {
    let b = ""; req.on("data", c => b += c); req.on("end", () => { items.push(JSON.parse(b).title); send(res, 201, {ok: true}); }); return;
  }
  if (req.method === "GET" && u.pathname === "/items") {
    const pat = u.searchParams.get("pattern") || "";
    if (SAFE && (pat.length > 100 || /\([^)]*[+*][^)]*\)[+*{]/.test(pat))) return send(res, 400, {error: "pattern not allowed"});
    let rx; try { rx = new RegExp(pat, "i"); } catch (e) { return send(res, 400, {error: "invalid pattern"}); }
    return send(res, 200, items.filter(t => rx.test(t)));
  }
  res.writeHead(200); res.end("ok");
}).listen(process.env.PORT || 3000, "127.0.0.1");
