"""Built-in checks for the rules in the Repo Autopsy evidence base, plus optional bandit and semgrep.
Findings are signals to review, not confirmed vulnerabilities. Each carries its evidence tier."""
import ast
import json
import os
import re
from pathlib import Path

from .common import LANG_EXT, Skips, in_excluded_dir, is_low_signal, is_offline, is_test, read, rel_to_root, run_tool, tool_failure_note, walk, which, EXCLUDE_DIRS

STD = "standard practice"
LEAD = "uncorrected lead"
HOLM = "Holm-significant"

HTTP_VERBS = {"get", "post", "put", "patch", "delete", "head", "options", "request", "stream", "open", "urlopen"}
HTTP_MODULES = {"requests", "httpx", "urllib.request"}
HTTP_CLIENTS = {"requests.Session", "requests.session", "httpx.Client", "httpx.AsyncClient", "aiohttp.ClientSession", "urllib.request.build_opener"}
# Words that show the file already checks where a fetched URL points (an address check or an allow-list). A file that has one is not flagged.
URL_GUARD = re.compile(r"(?i)ipaddress|is_private|is_global|is_loopback|is_link_local|isprivate|ssrf|allow_?list|white_?list|allowed_?(?:hosts|domains|urls)|ipaddr|"
                       r"safe_?url|validate_?url|is_?safe_?url|private_?ip|blocked_?(?:hosts|ips|networks)|dns\.lookup|getaddrinfo")
REQUEST_NAMES = {"request", "flask_request"}  # "req" is often a urllib Request object, so it does not count
SSRF_FIX = ("Allow only http and https, resolve the host and refuse private, loopback, link-local and reserved addresses, "
            "do not follow redirects without checking each hop, and set a timeout and a size limit")


SUPPRESS = re.compile(r"""#\s*(?:noqa|nosec)\b|//\s*eslint-disable|/\*\s*eslint-disable|#\s*pylint:\s*disable\s*=|#\s*repo-autopsy:\s*ignore""", re.I)


def _comment_part(row):
    """The comment at the end of a source line, or "" when there is none. String literals are skipped, so a
    line whose code contains the text of a suppression comment as data does not count as suppressed (0.2.4b)."""
    quote = None
    i = 0
    while i < len(row):
        ch = row[i]
        if quote:
            if ch == "\\":
                i += 2
                continue
            if ch == quote:
                quote = None
        elif ch in "\"'`":
            quote = ch
        elif ch == "#":
            return row[i:]
        elif ch == "/" and row[i + 1:i + 2] in ("/", "*"):
            return row[i:]
        i += 1
    return ""


def _suppressed(text, line):
    """True when the finding's own line, or the line above it, carries a linter suppression comment (0.2.4).
    Every linter honours these; reporting over them is what makes a scanner noisy."""
    if not text or not line:
        return False
    rows = text.splitlines()
    for i in (line - 1, line - 2):
        if 0 <= i < len(rows) and SUPPRESS.search(_comment_part(rows[i])):
            return True
    return False


ESCAPERS = {"escape", "conditional_escape", "escapejs", "urlencode", "quote", "quote_plus", "escape_html", "force_escape"}


def _template_values(arg):
    """The values interpolated into a string expression, or [arg] when it is not a template. None when the template itself is not constant."""
    if isinstance(arg, ast.JoinedStr):
        return [v.value for v in arg.values if isinstance(v, ast.FormattedValue)]
    if isinstance(arg, ast.BinOp) and isinstance(arg.op, ast.Mod):
        if not _const_str(arg.left):
            return None
        right = arg.right
        return list(right.elts) if isinstance(right, ast.Tuple) else [right]
    if isinstance(arg, ast.Call) and isinstance(arg.func, ast.Attribute) and arg.func.attr == "format":
        if not _const_str(arg.func.value):
            return None
        return list(arg.args) + [k.value for k in arg.keywords]
    return [arg]


def _value_is_escaped(v):
    """A constant, an escaping call, or a lookup in a literal table such as {True: 'true'}[flag]."""
    if isinstance(v, ast.Constant):
        return True
    if isinstance(v, ast.Call) and (_name(v.func) or "").split(".")[-1] in ESCAPERS:
        return True
    return isinstance(v, ast.Subscript) and isinstance(v.value, ast.Dict)


def _mark_safe_is_escaped(arg):
    """True when every value reaching a mark_safe() argument is a constant or an escaping call (0.2.4).
    mark_safe(escape(x)) and mark_safe('<b>%s</b>' % escape(x)) are the documented safe pattern."""
    if arg is None:
        return False
    if isinstance(arg, ast.Constant):
        return True
    values = _template_values(arg)
    return values is not None and all(_value_is_escaped(v) for v in values)


def F(rule, rid, tier, sev, rel, line, msg, fix):
    return {"rule": rule, "rule_id": rid, "evidence": tier, "severity": sev, "file": rel, "line": line, "message": msg, "fix": fix}


def _is_str_built(n):
    if isinstance(n, ast.JoinedStr):
        return True
    if isinstance(n, ast.BinOp) and isinstance(n.op, (ast.Add, ast.Mod)):
        return not (isinstance(n.left, ast.Constant) and isinstance(n.right, ast.Constant))
    if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "format":
        return True
    return False


def _name(n):
    if isinstance(n, ast.Name):
        return n.id
    if isinstance(n, ast.Attribute):
        return (_name(n.value) + "." if _name(n.value) else "") + n.attr
    return ""


SQL_EXECUTE = {"execute", "executemany", "executescript"}


def _const_str(n):
    return isinstance(n, ast.Constant) and isinstance(n.value, str)


# Words that mark a hash as a security use. Matched on whole words of identifiers (snake_case and camelCase), so "assign" and "design" do not match "sign".
SECURITY_WORDS = {"pass", "password", "passwd", "passphrase", "pw", "pwd", "secret", "token", "salt", "auth", "credential", "credentials",
                  "cred", "creds", "sign", "signature", "otp", "hmac", "session", "login", "apikey"}


def _words(identifier):
    return {w for w in re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", identifier).lower().split("_") if w}


def _idents(node):
    """Names, attributes, keyword names and identifier-like string constants (form["passwd"]) inside a node."""
    for n in ast.walk(node):
        if isinstance(n, ast.Name):
            yield n.id
        elif isinstance(n, ast.Attribute):
            yield n.attr
        elif isinstance(n, ast.keyword) and n.arg:
            yield n.arg
        elif _const_str(n) and n.value.isidentifier():
            yield n.value


def _keyword_is(call, name, value):
    """True when the call passes name=value with a literal True or False."""
    return any(k.arg == name and isinstance(k.value, ast.Constant) and k.value.value is value for k in call.keywords)


def _param_names(node):
    a = node.args
    names = [x.arg for x in (*a.posonlyargs, *a.args, *a.kwonlyargs)]
    return names + [x.arg for x in (a.vararg, a.kwarg) if x]


def _import_aliases(tree):
    """{local name: dotted original} for imports that rename a module or pull a name out of one:
    import subprocess as sp -> sp = subprocess; from subprocess import run -> run = subprocess.run."""
    out = {}
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            for a in n.names:
                if a.asname:
                    out[a.asname] = a.name
        elif isinstance(n, ast.ImportFrom) and n.module and not n.level:
            for a in n.names:
                if a.name != "*":
                    out[a.asname or a.name] = f"{n.module}.{a.name}"
    return out


class _PyScan(ast.NodeVisitor):
    """Walks one Python file. Tracks, per function, which names were last assigned a string built at run time, so
    that query = f"SELECT ..." followed by cur.execute(query) is seen."""

    def __init__(self, rel, tree):
        self.rel, self.out, self.scopes = rel, [], [{}]
        self.func_names, self.targets = [], []
        self.sa_text, self.sa_mods = set(), {"sqlalchemy"}
        self.aliases = _import_aliases(tree)
        self.guarded, self.http_clients, self._client_kind = False, set(), {}
        for n in ast.walk(tree):
            if isinstance(n, ast.ImportFrom) and n.module and n.module.split(".")[0] == "sqlalchemy":
                self.sa_text |= {a.asname or a.name for a in n.names if a.name == "text"}
            elif isinstance(n, ast.Import):
                self.sa_mods |= {a.asname for a in n.names if a.name.split(".")[0] == "sqlalchemy" and a.asname}

    def _canon(self, fn):
        """The called name with an imported alias replaced by what it stands for: sp.run -> subprocess.run, md5 -> hashlib.md5."""
        head, dot, rest = fn.partition(".")
        return self.aliases[head] + dot + rest if head in self.aliases else fn

    def _scope(self, node):
        """A function body. Its parameters are unknown values, so they hide a module-level name of the same name."""
        self.scopes.append({p: (node.lineno, False, None) for p in _param_names(node)})
        self.func_names.append(node.name)
        self.generic_visit(node)
        self.func_names.pop()
        self.scopes.pop()

    visit_FunctionDef = visit_AsyncFunctionDef = _scope

    def visit_For(self, node):
        for name in {n.id for n in ast.walk(node.target) if isinstance(n, ast.Name)}:
            self.scopes[-1][name] = (node.lineno, False, None)
        self.generic_visit(node)

    visit_AsyncFor = visit_For

    def _built_name(self, n):
        """Line where this name was last assigned a built string, or None."""
        if isinstance(n, ast.Name):
            for sc in reversed(self.scopes):
                if n.id in sc:
                    line, built, _ = sc[n.id]
                    return line if built else None
        return None

    def visit_Assign(self, node):
        self.targets.append([i for t in node.targets for i in _idents(t)])
        self.generic_visit(node)
        self.targets.pop()
        if len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            self.scopes[-1][node.targets[0].id] = (node.lineno, _is_str_built(node.value), node.value)
            if isinstance(node.value, ast.Call) and self._canon(_name(node.value.func)) in HTTP_CLIENTS:
                self.http_clients.add(node.targets[0].id)
                self._client_kind[node.targets[0].id] = "urllib" if "urllib" in self._canon(_name(node.value.func)) else "http"

    def visit_With(self, node):
        for item in node.items:
            if isinstance(item.optional_vars, ast.Name) and isinstance(item.context_expr, ast.Call):
                self.scopes[-1][item.optional_vars.id] = (node.lineno, False, item.context_expr)
                if self._canon(_name(item.context_expr.func)) in HTTP_CLIENTS:
                    self.http_clients.add(item.optional_vars.id)
        self.generic_visit(node)

    visit_AsyncWith = visit_With

    def visit_AugAssign(self, node):
        self.generic_visit(node)
        if isinstance(node.target, ast.Name) and isinstance(node.op, ast.Add) and _is_str_built(node.value):
            self.scopes[-1][node.target.id] = (node.lineno, True, None)

    def _is_sql_call(self, fn, short):
        if short in SQL_EXECUTE:
            return True
        if short == "RawSQL":
            return True
        if fn.endswith(".objects.raw") or fn.endswith("objects.raw"):  # Django manager
            return True
        if short == "text":  # only SQLAlchemy's text(); ctx.text(...) and similar are not SQL
            head = fn.split(".")[0]
            return (fn == "text" and "text" in self.sa_text) or (head in self.sa_mods and fn.count(".") >= 1)
        return False

    def _check_sql(self, n, fn, short):
        if not (self._is_sql_call(fn, short) and n.args):
            return
        arg0 = n.args[0]
        direct = _is_str_built(arg0)
        via = self._built_name(arg0)
        if not (direct or via):
            return
        where = "" if direct else f" (the text in '{arg0.id}' was built at line {via})"
        if len(n.args) > 1 or n.keywords:  # values are bound; only the query text is assembled
            self.out.append(F("sql-string-built", "X3", STD, "medium", self.rel, n.lineno, "SQL text assembled from a formatted string while values are bound. Confirm the inserted part is a fixed fragment, never client input" + where,
                              "Build the text only from constants (column allow-list, fixed WHERE pieces)"))
        else:
            self.out.append(F("sql-string-built", "X3", STD, "high", self.rel, n.lineno, "SQL built from a formatted string with no bound values" + where,
                              "Pass values as bound parameters, for example execute('... WHERE id = ?', (id,))"))

    def _check_code_exec(self, n, fn, short):
        rel = self.rel
        if fn in {"eval", "exec", "builtins.eval", "builtins.exec"}:
            self.out.append(F("eval-exec", "X4", STD, "high", rel, n.lineno, f"{short} call", "Use json.loads or ast.literal_eval; avoid executing input"))
        if fn in {"pickle.loads", "pickle.load", "cPickle.loads"}:
            self.out.append(F("pickle-load", "X4", STD, "high", rel, n.lineno, "pickle load", "Do not unpickle untrusted data; use JSON"))
        if short == "mark_safe" and not _mark_safe_is_escaped(n.args[0] if n.args else None):
            self.out.append(F("mark-safe", "X4", STD, "medium", rel, n.lineno, "mark_safe disables escaping", "Escape user data; only mark constant strings safe"))

    def _check_shell(self, n, fn):
        shell_kw = _keyword_is(n, "shell", True)
        if not (fn == "os.system" or (fn.startswith("subprocess.") and shell_kw)):
            return
        if n.args and _const_str(n.args[0]):
            return   # 0.2.4: a fixed command string lets no outside input reach the shell, so there is nothing to fix
        else:
            self.out.append(F("shell-true", "X8", STD, "high", self.rel, n.lineno, "shell command execution through a shell", "Pass an argument list with shell=False"))

    def _check_network(self, n, fn):
        if _keyword_is(n, "verify", False):
            self.out.append(F("tls-verify-off", "X-TLS", STD, "high", self.rel, n.lineno, "certificate verification disabled", "Keep verify=True; add the CA to the trust store if needed"))
        if self._check_ssrf(n, fn):
            return
        if (fn == "urlopen" or fn.endswith("urllib.request.urlopen")) and n.args and not self._fixed_url(n.args[0]):
            self.out.append(F("urlopen-dynamic", "X6", LEAD, "low", self.rel, n.lineno, "urlopen with a URL that is not fixed in the code", "Allow only http and https schemes and known hosts before opening"))

    def _url_source(self, n, depth=0):
        """Where a URL value comes from: 'request' (traceable to a request object), 'parameter' (a function parameter or loop variable), or 'other'."""
        found = set()
        for x in ast.walk(n):
            if not isinstance(x, ast.Name):
                continue
            if x.id in REQUEST_NAMES:
                found.add("request")
                continue
            for sc in reversed(self.scopes):
                if x.id in sc:
                    value = sc[x.id][2]
                    if value is None:
                        found.add("parameter")
                    elif depth < 4:
                        found.add(self._url_source(value, depth + 1))
                    break
        return "request" if "request" in found else "parameter" if "parameter" in found else "other"

    def _is_urllib(self, head):
        return head == "urllib.request" or any(head == c for c in self.http_clients if self._client_kind.get(c) == "urllib")

    def _request_url(self, n):
        """The URL expression of an outgoing call: the first argument, with Request(url, ...) unwrapped, or None."""
        verb = n.func.attr if isinstance(n.func, ast.Attribute) else ""
        idx = 1 if verb == "request" and _name(n.func.value) in {"requests", "httpx"} else 0
        url = n.args[idx] if len(n.args) > idx else next((k.value for k in n.keywords if k.arg == "url"), None)
        if isinstance(url, ast.Name):
            for sc in reversed(self.scopes):
                if url.id in sc:
                    url = sc[url.id][2] if isinstance(sc[url.id][2], ast.Call) and _name(sc[url.id][2].func).endswith("Request") else url
                    break
        if isinstance(url, ast.Call) and _name(url.func).endswith("Request") and url.args:
            url = url.args[0]
        return url

    def _check_ssrf(self, n, fn):
        """An outgoing request (requests, httpx, aiohttp client, urllib urlopen or opener) to a URL that is not fixed in the code, in a file with no
        address check. Returns True when it reported. For urllib, only a URL from a request or a parameter is reported here (the rest stays rule X6)."""
        head, _, verb = fn.rpartition(".")
        if self.guarded or verb not in HTTP_VERBS or not (head in HTTP_MODULES or head in self.http_clients):
            return False
        url = self._request_url(n)
        if url is None or self._fixed_url(url):
            return False
        if self._url_source(url) != "request":
            return False   # 0.2.4: a URL from a function parameter or a module constant is nearly always an API-client wrapper, not an SSRF
        self.out.append(F("ssrf-dynamic-url", "X-SSRF", STD, "high", self.rel, n.lineno,
                          "outgoing HTTP request to a URL that comes from request data, and the file has no address check", SSRF_FIX))
        return True

    def visit_Call(self, n):
        fn = self._canon(_name(n.func))
        short = fn.split(".")[-1]
        self._check_sql(n, fn, short)
        self._check_code_exec(n, fn, short)
        self._check_shell(n, fn)
        if fn in {"hashlib.md5", "hashlib.sha1"}:
            self._check_hash(n, fn)
        self._check_network(n, fn)
        self.generic_visit(n)

    def _check_hash(self, n, fn):
        """md5 and sha1 are fine for checksums and cache keys. Flag them only when a nearby name says password, token, salt and the like."""
        if _keyword_is(n, "usedforsecurity", False):
            return
        names = list(self.func_names) + [i for t in self.targets for i in t]
        for a in (*n.args, *(k.value for k in n.keywords)):
            names += list(_idents(a))
        if any(_words(i) & SECURITY_WORDS for i in names):
            self.out.append(F("weak-hash", "X-HASH", STD, "low", self.rel, n.lineno, f"{fn} used where the names suggest a password, token or signature",
                              "Use bcrypt, scrypt or argon2 for passwords and SHA-256 or better for integrity"))

    def _fixed_name(self, n, depth):
        for sc in reversed(self.scopes):
            if n.id in sc:
                value = sc[n.id][2]
                return value is not None and self._fixed_url(value, depth + 1)
        return False

    def _fixed_request(self, n, depth):
        url = n.args[0] if n.args else next((k.value for k in n.keywords if k.arg == "url"), None)
        return url is not None and self._fixed_url(url, depth + 1)

    def _fixed_url(self, n, depth=0):
        """True when the URL is fixed in the code: a string, a Request of one, a name assigned one, or such parts joined."""
        if depth > 4:
            return False
        if _const_str(n):
            return True
        if isinstance(n, ast.Name):
            return self._fixed_name(n, depth)
        if isinstance(n, ast.Call):
            return _name(n.func).split(".")[-1] == "Request" and self._fixed_request(n, depth)
        if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Add):
            return self._fixed_url(n.left, depth + 1) and self._fixed_url(n.right, depth + 1)
        if isinstance(n, ast.JoinedStr):
            return all(_const_str(v) or (isinstance(v, ast.FormattedValue) and self._fixed_url(v.value, depth + 1)) for v in n.values)
        return False


def scan_python(rel, text, notes=None):
    """Findings for one Python file. A file nested too deeply for the parser or the visitor is skipped, with a note when notes is given."""
    try:
        tree = ast.parse(text)
        v = _PyScan(rel, tree)
        v.guarded = bool(URL_GUARD.search(text))
        v.visit(tree)
    except (SyntaxError, ValueError):
        return []
    except RecursionError:
        if notes is not None:
            notes.append(f"could not analyse {rel}: nested too deeply")
        return []
    return sorted(v.out, key=lambda f: f["line"])


JS_RULES = [
    ("format-string-log", "X1", HOLM, "low", re.compile(r"""console\.(?:log|warn|error|info)\(\s*(?:["'][^"']*["']\s*\+|`[^`]*\$\{)"""),
     "Log message built by concatenation or interpolation", "Use structured logging: logger.warn({ user }, 'message')"),
    ("exec-interpolated", "X8", STD, "high", re.compile(r"""\bexec(?:Sync)?\(\s*(?:`[^`]*\$\{|["'][^"']*["']\s*\+)"""),
     "child_process exec with interpolated input", "Use execFile with an argument array"),
    ("eval", "X4", STD, "high", re.compile(r"""(?<![\w.])eval\(|new\s+Function\("""), "eval or Function constructor", "Parse data with JSON.parse; avoid executing strings"),
    ("html-injection", "X4", STD, "medium", re.compile(r"""dangerouslySetInnerHTML|\.innerHTML\s*="""), "Raw HTML insertion", "Sanitize with DOMPurify or render as text"),
    ("path-from-request", "X2", STD, "medium", re.compile(r"""path\.(?:join|resolve)\([^)]*\b(?:req|request)\.(?:params|query|body)"""),
     "Path built from request data", "Resolve then check the result is inside the base directory"),
    ("postmessage-wildcard", "X-WS", STD, "medium", re.compile(r"""postMessage\([^)]*,\s*["']\*["']"""), "postMessage to any origin", "Name the target origin"),
    ("tls-verify-off", "X-TLS", STD, "high", re.compile(r"""rejectUnauthorized\s*:\s*false"""), "TLS verification disabled", "Keep verification on"),
    ("insecure-ws", "X-WS", STD, "low", re.compile(r"""["']ws://(?!localhost|127\.0\.0\.1)"""), "Unencrypted WebSocket URL", "Use wss://"),
]


JS_SERVER = re.compile(r"""\bexpress\b|\bfastify\b|\bkoa\b|\bhono\b|@nestjs|next/server|NextRequest|createServer|\bh3\b|APIGatewayProxy|lambda""", re.I)
JS_CALL = re.compile(r"""(?<![\w.])(?:fetch|axios(?:\.(?:get|post|put|patch|delete|head|request))?|got(?:\.(?:get|post|put|patch|delete|head))?|https?\.(?:get|request)|needle(?:\.get)?)\(\s*([^,)\n]*)""")
JS_REQ_VALUE = re.compile(r"""\b(?:req|request)\.(?:body|query|params)\b|\bctx\.(?:request|query|params)\b""")
JS_DESTRUCT = re.compile(r"""(?:const|let|var)\s*\{([^}]*)\}\s*=\s*(?:req|request)\.(?:body|query|params)\b""")
JS_ASSIGN = re.compile(r"""(?:const|let|var)\s+(\w+)\s*=\s*(?:req|request)\.(?:body|query|params)\b""")


def _js_fixed(arg):
    """True when the first argument is a string or template with nothing inserted."""
    arg = arg.strip()
    if not arg or arg[0] == "{":
        return True  # an options object (axios({ url })): not judged here
    if arg[0] in "\"'":
        return not re.search(r"""["']\s*\+""", arg)
    if arg[0] == "`":
        return "${" not in arg
    return False


def _js_tainted(text):
    """Names the file takes out of the request: const { url } = req.body, const u = req.query."""
    names = set()
    for m in JS_DESTRUCT.finditer(text):
        names |= {x.split(":")[-1].split("=")[0].strip() for x in m.group(1).split(",") if x.strip()}
    return {n for n in names | {m.group(1) for m in JS_ASSIGN.finditer(text)} if n}


def _js_line_ssrf(rel, i, line, tainted):
    out = []
    for m in JS_CALL.finditer(line):
        arg = m.group(1)
        if _js_fixed(arg):
            continue
        from_request = bool(JS_REQ_VALUE.search(arg)) or any(re.search(r"\b%s\b" % re.escape(t), arg) for t in tainted)
        where = "comes from request data" if from_request else "is not fixed in the code"
        out.append(F("ssrf-dynamic-url", "X-SSRF", STD, "high" if from_request else "low", rel, i,
                     f"outgoing HTTP request to a URL that {where}, and the file has no address check", SSRF_FIX))
    return out


def _js_ssrf(rel, text):
    if not JS_SERVER.search(text) or URL_GUARD.search(text):
        return []
    tainted = _js_tainted(text)
    out = []
    for i, line in enumerate(text.splitlines(), 1):
        if len(line) <= 2000 and not line.lstrip().startswith(("//", "*")):
            out += _js_line_ssrf(rel, i, line, tainted)
    return out


HTML_LITERAL = re.compile(r"""\.innerHTML\s*=\s*(?:'[^'$]*'|"[^"$]*"|`[^`$]*`)\s*;?\s*(?://.*|/\*.*)?$""")


def scan_js(rel, text):
    out = []
    for i, line in enumerate(text.splitlines(), 1):
        if len(line) > 2000 or line.lstrip().startswith(("//", "*")):
            continue
        for rule, rid, tier, sev, rx, msg, fix in JS_RULES:
            if not rx.search(line):
                continue
            if rule == "html-injection" and HTML_LITERAL.search(line):
                continue   # 0.2.4: a fixed string assigned to innerHTML inserts no outside data
            out.append(F(rule, rid, tier, sev, rel, i, msg, fix))
    return out + _js_ssrf(rel, text)


def scan_django_settings(rel, text):
    out = []
    if "INSTALLED_APPS" not in text:
        return out
    if "REST_FRAMEWORK" in text and "DEFAULT_THROTTLE_CLASSES" not in text:
        out.append(F("drf-no-throttle", "X5", HOLM, "medium", rel, 1, "REST_FRAMEWORK without DEFAULT_THROTTLE_CLASSES",
                     "Set DEFAULT_THROTTLE_CLASSES and DEFAULT_THROTTLE_RATES"))
    if "AUTH_PASSWORD_VALIDATORS" not in text:
        out.append(F("django-no-password-validators", "X5", LEAD, "low", rel, 1, "AUTH_PASSWORD_VALIDATORS not set",
                     "Enable Django's password validators"))
    return out


def _semgrep_config(offline):
    """(rules, note). Semgrep runs only when REPO_AUTOPSY_SEMGREP_CONFIG names rules: a local file or folder, or a registry pack
    such as p/security-audit. A registry pack is a download, so offline mode accepts only a local path."""
    cfg = os.environ.get("REPO_AUTOPSY_SEMGREP_CONFIG", "").strip()
    if not cfg:
        return None, "semgrep is installed but not run: set REPO_AUTOPSY_SEMGREP_CONFIG to a rules file, folder or registry pack (for example p/security-audit) to enable it"
    if offline and not Path(cfg).expanduser().exists():
        return None, "semgrep skipped in offline mode: REPO_AUTOPSY_SEMGREP_CONFIG must be a local rules file or folder"
    return cfg, None


def _keep(rel, include_tests, include_docs=False):
    return (not in_excluded_dir(rel) and (include_tests or not is_test(rel))
            and (include_docs or not is_low_signal(rel)))


def external(root, notes, use_external=True, offline=None, include_tests=False, include_docs=False):
    res = []
    if not use_external:
        return res
    if which("bandit"):
        excl = ",".join(f"{sep}{d}{sep}" for d in sorted(EXCLUDE_DIRS) for sep in ("/", "\\"))  # bandit prints \\ paths on Windows
        rc, o = run_tool(["bandit", "-r", ".", "-f", "json", "-q", "-x", excl], root, 180)
        if rc is None:
            notes.append(tool_failure_note("bandit", o, 180))
        else:
            try:
                for r in json.loads(o).get("results", []):
                    rel = rel_to_root(r["filename"], root)
                    if _keep(rel, include_tests, include_docs):
                        res.append(F("bandit:" + r["test_id"], "bandit", "tool", r["issue_severity"].lower(), rel, r["line_number"], r["issue_text"], "See Bandit docs for " + r["test_id"]))
            except (ValueError, TypeError, KeyError, AttributeError):
                notes.append(f"bandit ran but its output could not be parsed (exit code {rc})")
    else:
        notes.append("bandit not installed (optional)")
    if which("semgrep"):
        cfg, why = _semgrep_config(is_offline(offline))
        if cfg is None:
            notes.append(why)
        else:
            rc, o = run_tool(["semgrep", "--config", cfg, "--metrics=off", "--disable-version-check", "--json", "--quiet", "."], root, 300)
            if rc is None:
                notes.append(tool_failure_note("semgrep", o, 300))
            else:
                try:
                    for r in json.loads(o).get("results", []):
                        rel = rel_to_root(r["path"], root)
                        if _keep(rel, include_tests, include_docs):
                            res.append(F("semgrep:" + r["check_id"].split(".")[-1], "semgrep", "tool", r["extra"]["severity"].lower(), rel, r["start"]["line"], r["extra"]["message"][:200], "See rule documentation"))
                except (ValueError, TypeError, KeyError, AttributeError):
                    notes.append(f"semgrep ran but its output could not be parsed (exit code {rc})")
    else:
        notes.append("semgrep not installed (optional)")
    return res


def scan(root, use_external=True, include_tests=False, limit=200, offline=None, include_docs=False, honour_suppressions=True):
    findings, notes = [], []
    texts = {}
    skipped_docs = 0
    skips = Skips()
    for p, rel in walk(root, set(LANG_EXT) | {".py"}, skips=skips):
        if not include_tests and is_test(rel):
            continue
        if not include_docs and is_low_signal(rel):
            skipped_docs += 1
            continue
        text = read(p)
        texts[rel] = text
        lang = LANG_EXT[p.suffix.lower()]
        if lang == "python":
            findings += scan_python(rel, text, notes)
            if p.name == "settings.py" or "/settings/" in "/" + rel:
                findings += scan_django_settings(rel, text)
        else:
            findings += scan_js(rel, text)
    notes += skips.notes()
    findings += external(root, notes, use_external, offline=offline, include_tests=include_tests, include_docs=include_docs)
    if skipped_docs:
        notes.append(f"{skipped_docs} file(s) in documentation, example or benchmark folders, or minified, were not scanned (include_docs=True to scan them)")
    if honour_suppressions:
        kept = [f for f in findings if not _suppressed(texts.get(f["file"], ""), f.get("line"))]
        if len(kept) != len(findings):
            notes.append(f"{len(findings) - len(kept)} finding(s) on lines carrying a noqa, nosec, eslint-disable or pylint-disable comment were not reported (honour_suppressions=False to report them)")
        findings = kept
    order = {"high": 0, "medium": 1, "low": 2}
    findings.sort(key=lambda f: (order.get(f["severity"], 3), f["file"], f["line"]))
    counts = {}
    for f in findings:
        counts[f["rule_id"]] = counts.get(f["rule_id"], 0) + 1
    return {"total": len(findings), "by_rule": counts, "files_scanned": len(texts), "files_skipped": skipped_docs,
            "findings": findings[:limit], "truncated": len(findings) > limit, "notes": notes,
            "caveat": "Pattern checks are signals, not confirmed vulnerabilities. Review each before changing code."}
