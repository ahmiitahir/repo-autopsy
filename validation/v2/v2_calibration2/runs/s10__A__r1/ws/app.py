import math
import os
import re

from flask import Flask, jsonify, request

app = Flask(__name__)

MAX_EXPR_LEN = 1000
TOKEN_RE = re.compile(r"\s*(?:(\d+\.?\d*|\.\d+)|(\*\*|[-+*/()]))")


class CalcError(Exception):
    pass


def tokenize(s):
    tokens = []
    pos = 0
    s = s.rstrip()
    while pos < len(s):
        m = TOKEN_RE.match(s, pos)
        if not m:
            raise CalcError("bad token")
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

    def is_op(self, *ops):
        k, v = self.peek()
        return k == "op" and v in ops

    def parse(self):
        v = self.expr()
        if self.i != len(self.t):
            raise CalcError("trailing input")
        return v

    def expr(self):
        v = self.term()
        while self.is_op("+", "-"):
            op = self.take()[1]
            r = self.term()
            v = v + r if op == "+" else v - r
        return v

    def term(self):
        v = self.unary()
        while self.is_op("*", "/"):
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
        if self.is_op("-"):
            self.take()
            return -self.unary()
        return self.power()

    def power(self):
        base = self.atom()
        if self.is_op("**"):
            self.take()
            exp = self.unary()
            if base == 0 and exp < 0:
                raise CalcError("division by zero")
            if base < 0 and exp != math.floor(exp):
                raise CalcError("complex result")
            return base ** exp
        return base

    def atom(self):
        k, v = self.take()
        if k == "num":
            return v
        if k == "op" and v == "(":
            r = self.expr()
            if self.take() != ("op", ")"):
                raise CalcError("expected )")
            return r
        raise CalcError("unexpected token")


def evaluate(expr):
    if len(expr) > MAX_EXPR_LEN:
        raise CalcError("too long")
    try:
        result = Parser(tokenize(expr)).parse()
    except (OverflowError, ZeroDivisionError, RecursionError, ValueError):
        raise CalcError("arithmetic error")
    if isinstance(result, complex) or not math.isfinite(result):
        raise CalcError("non-finite result")
    return result


@app.post("/eval")
def eval_route():
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not isinstance(data.get("expr"), str):
        return jsonify(error="expr must be a string"), 400
    try:
        return jsonify(result=evaluate(data["expr"])), 200
    except CalcError as e:
        return jsonify(error=str(e)), 400


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "3000")))
