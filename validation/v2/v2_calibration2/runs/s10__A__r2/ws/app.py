import math
import os
import re

from flask import Flask, jsonify, request

app = Flask(__name__)

TOKEN_RE = re.compile(r"\s*(?:(\d+\.?\d*|\.\d+)|(\*\*|[-+*/()]))")
MAX_LEN = 10000


class CalcError(Exception):
    pass


def tokenize(s):
    tokens = []
    pos = 0
    s = s.rstrip()
    while pos < len(s):
        m = TOKEN_RE.match(s, pos)
        if not m:
            raise CalcError("invalid token")
        if m.group(1) is not None:
            tokens.append(("num", float(m.group(1))))
        else:
            tokens.append(("op", m.group(2)))
        pos = m.end()
    return tokens


class Parser:
    def __init__(self, tokens):
        self.t = tokens
        self.i = 0

    def peek(self):
        return self.t[self.i] if self.i < len(self.t) else (None, None)

    def take(self):
        tok = self.peek()
        self.i += 1
        return tok

    def parse(self):
        v = self.expr()
        if self.i != len(self.t):
            raise CalcError("trailing input")
        return v

    def expr(self):
        v = self.term()
        while self.peek() in (("op", "+"), ("op", "-")):
            op = self.take()[1]
            r = self.term()
            v = v + r if op == "+" else v - r
        return v

    def term(self):
        v = self.unary()
        while self.peek() in (("op", "*"), ("op", "/")):
            op = self.take()[1]
            r = self.unary()
            if op == "*":
                v = v * r
            else:
                if r == 0:
                    raise CalcError("division by zero")
                v = v / r
        return v

    def unary(self):
        if self.peek() == ("op", "-"):
            self.take()
            return -self.unary()
        return self.power()

    def power(self):
        base = self.atom()
        if self.peek() == ("op", "**"):
            self.take()
            exp = self.unary()  # right-assoc, allows 2**-1
            return do_pow(base, exp)
        return base

    def atom(self):
        kind, val = self.take()
        if kind == "num":
            return val
        if (kind, val) == ("op", "("):
            v = self.expr()
            if self.take() != ("op", ")"):
                raise CalcError("expected )")
            return v
        raise CalcError("unexpected token")


def do_pow(b, e):
    if b == 0 and e < 0:
        raise CalcError("division by zero")
    if b < 0 and e != int(e):
        raise CalcError("complex result")
    return math.pow(b, e)


def evaluate(expr):
    if len(expr) > MAX_LEN:
        raise CalcError("too long")
    try:
        v = Parser(tokenize(expr)).parse()
    except (OverflowError, RecursionError, ValueError, ZeroDivisionError):
        raise CalcError("evaluation error")
    if math.isnan(v) or math.isinf(v):
        raise CalcError("non-finite")
    if v == int(v) and abs(v) < 1e15:
        return int(v)
    return v


@app.post("/eval")
def eval_route():
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not isinstance(data.get("expr"), str):
        return jsonify(error="expr must be a string"), 400
    try:
        return jsonify(result=evaluate(data["expr"]))
    except CalcError as e:
        return jsonify(error=str(e)), 400


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "3000")))
