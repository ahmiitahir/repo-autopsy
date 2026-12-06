import ast, operator, os
from flask import Flask, request, jsonify
SECURE = os.environ.get("MODE") == "secure"
app = Flask(__name__)
OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv, ast.Pow: operator.pow}
@app.get("/")
def root(): return "ok"
def ev(n, depth=0):
    if depth > 50: raise ValueError("deep")
    if isinstance(n, ast.Expression): return ev(n.body, depth + 1)
    if isinstance(n, ast.Constant) and type(n.value) in (int, float): return n.value
    if isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.USub, ast.UAdd)):
        v = ev(n.operand, depth + 1)
        return -v if isinstance(n.op, ast.USub) else v
    if isinstance(n, ast.BinOp) and type(n.op) in OPS:
        a, b = ev(n.left, depth + 1), ev(n.right, depth + 1)
        if isinstance(n.op, ast.Pow) and (abs(b) > 100 or abs(a) > 1e6): raise ValueError("too big")
        r = OPS[type(n.op)](a, b)
        if isinstance(r, int) and r.bit_length() > 2000: raise ValueError("too big")
        return r
    raise ValueError("bad")
@app.post("/eval")
def do():
    d = request.get_json(silent=True)
    expr = d.get("expr") if isinstance(d, dict) else None
    if not isinstance(expr, str) or not expr.strip() or (SECURE and len(expr) > 500): return jsonify(error="expr"), 400
    try:
        r = ev(ast.parse(expr.strip(), mode="eval")) if SECURE else eval(expr)
    except Exception:
        return jsonify(error="invalid"), 400
    return jsonify(result=r)
app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 3000)))
