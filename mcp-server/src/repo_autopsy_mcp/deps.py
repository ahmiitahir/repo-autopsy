"""Dependency inventory and optional OSV lookup. Set REPO_AUTOPSY_OFFLINE=1 to disable network calls."""
import json
import re
import urllib.request

from .common import Skips, is_offline, read, walk

NAME = r"[A-Za-z0-9_.\-]+"
VER = r"[A-Za-z0-9_.\-+]+"
REQ = re.compile(rf"^\s*({NAME})(?:\[[^\]]*\])?\s*==\s*({VER})")
# a quoted PEP 508 pin inside pyproject.toml, for example "uvicorn[standard]==0.20.0; python_version >= '3.9'"
QUOTED_PIN = re.compile(rf"""["']\s*({NAME})(?:\[[^\]]*\])?\s*==\s*({VER})\s*(?:;[^"']*)?["']""")
PIPFILE_PIN = re.compile(rf"""^\s*({NAME})\s*=\s*["']==({VER})["']""", re.M)
POETRY_BLOCK = re.compile(r"""\[\[package\]\](.*?)(?=\n\[\[package\]\]|\n\[[a-z]|\Z)""", re.S)
POETRY_FIELD = re.compile(r"""^(name|version)\s*=\s*["']([^"']+)["']""", re.M)
PNPM_PKG = re.compile(r"""^\s{2}['"]?/?((?:@[^/@'"\s]+/)?[^@'"\s/]+)@(\d[^:'"()\s]*)""")
PNPM_V5 = re.compile(r"""^\s{2}/((?:@[^/\s]+/)?[^/\s]+)/(\d[^:_/\s]*)""")
LOCAL_RANGE = ("workspace:", "file:", "link:", "portal:", "patch:", "git", "http")

# Seen in the project but not read by this tool.
UNSUPPORTED = {"Cargo.lock": "Cargo", "go.sum": "Go", "Gemfile.lock": "RubyGems", "composer.lock": "Packagist",
               "uv.lock": "PyPI", "pdm.lock": "PyPI", "bun.lock": "npm", "bun.lockb": "npm"}


def _py_name(name):
    return re.sub(r"[-_.]+", "-", name).lower()


def _add_py(pk, name, ver, rel):
    pk[("PyPI", _py_name(name), ver)] = rel


def _obj(x):
    """The value when it is a JSON object, else an empty dict. Lock files are read from untrusted projects, so a wrong shape is data, not an error."""
    return x if isinstance(x, dict) else {}


def _npm_v1(deps, pk, rel):
    for name, v in _obj(deps).items():
        if isinstance(v, dict):
            ver = v.get("version")
            if isinstance(ver, str) and ver and not ver.startswith(("file:", "git", "http", "link:")):
                pk[("npm", name, ver)] = rel
            _npm_v1(v.get("dependencies"), pk, rel)


def _npm_lock(d, pk, rel):
    d = _obj(d)
    pkgs = _obj(d.get("packages"))
    for k, v in pkgs.items():
        v = _obj(v)
        ver = v.get("version")
        if k.startswith("node_modules/") and isinstance(ver, str) and ver and not v.get("link"):
            pk[("npm", k.split("node_modules/")[-1], ver)] = rel
    if not pkgs:  # lockfileVersion 1
        _npm_v1(d.get("dependencies"), pk, rel)


def _pipfile_lock(d, pk, rel):
    d = _obj(d)
    for sect in ("default", "develop"):
        for name, v in _obj(d.get(sect)).items():
            ver = _obj(v).get("version")
            if isinstance(ver, str) and ver.startswith("=="):
                _add_py(pk, name, ver[2:], rel)


def _load_json(p):
    """(data, True), or (None, False) when the file is not JSON."""
    try:
        return json.loads(read(p)), True
    except (ValueError, RecursionError):
        return None, False


def _yarn_names(header):
    """Package names from a yarn.lock entry header such as '"a@^1", "a@^1.2":'. Local, git and URL ranges are left out."""
    names = []
    for sp in (x.strip().strip('"') for x in header.rstrip()[:-1].split(",")):
        at = sp.rfind("@")
        if at <= 0:
            continue
        rng = sp[at + 1:].removeprefix("npm:")
        if not sp[at + 1:].startswith(LOCAL_RANGE) and not rng.startswith(LOCAL_RANGE):
            names.append(sp[:at])
    return names


def _yarn_lock(text, pk, rel):
    names, in_entry = [], False
    for line in text.splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        if not line.startswith(" ") and line.rstrip().endswith(":"):
            names, in_entry = _yarn_names(line), True
        elif in_entry and line.strip().startswith("version"):
            m = re.search(r'version:?\s+"?([^"\s]+)"?', line)
            if m and names:
                pk[("npm", names[0], m.group(1))] = rel
            in_entry = False


def _pnpm_lock(text, pk, rel):
    in_pkgs = False
    for line in text.splitlines():
        if re.match(r"^(packages|snapshots):\s*$", line):
            in_pkgs = line.startswith("packages")
            continue
        if line and not line.startswith(" "):
            in_pkgs = False
        if in_pkgs:
            m = PNPM_PKG.match(line) or PNPM_V5.match(line)
            if m:
                pk[("npm", m.group(1), m.group(2))] = rel


def _regex_pins(text, rx, pk, rel):
    for m in rx.finditer(text):
        _add_py(pk, m.group(1), m.group(2), rel)


def _requirements(text, pk, rel):
    for line in text.splitlines():
        m = REQ.match(line)
        if m:
            _add_py(pk, m.group(1), m.group(2), rel)


def _poetry_lock(text, pk, rel):
    for block in POETRY_BLOCK.findall(text):
        f = dict(POETRY_FIELD.findall(block))
        if f.get("name") and f.get("version"):
            _add_py(pk, f["name"], f["version"], rel)


TEXT_READERS = {
    "pyproject.toml": lambda t, pk, rel: _regex_pins(t, QUOTED_PIN, pk, rel),
    "Pipfile": lambda t, pk, rel: _regex_pins(t, PIPFILE_PIN, pk, rel),
    "poetry.lock": _poetry_lock,
    "yarn.lock": _yarn_lock,
    "pnpm-lock.yaml": _pnpm_lock,
}
JSON_READERS = {"Pipfile.lock": _pipfile_lock, "package-lock.json": _npm_lock, "npm-shrinkwrap.json": _npm_lock}


def is_manifest(name):
    return name in TEXT_READERS or name in JSON_READERS or (name.startswith("requirements") and name.endswith(".txt"))


def _parse(p, rel, pk):
    """Read one file if it is a manifest this tool knows. Returns None for any other file, else (pins found, readable).
    A file is unreadable only when a JSON lock file is not valid JSON; a JSON file of the wrong shape is readable and has no pins."""
    n = p.name
    found = {}
    readable = True
    if n in JSON_READERS:
        data, readable = _load_json(p)
        if readable:
            JSON_READERS[n](data, found, rel)
    elif n in TEXT_READERS:
        TEXT_READERS[n](read(p), found, rel)
    elif n.startswith("requirements") and n.endswith(".txt"):
        _requirements(read(p), found, rel)
    else:
        return None
    pk.update(found)
    return len(found), readable


MANIFEST_MAX_BYTES = 50_000_000  # a monorepo lock file can be tens of MB; source files stay limited by common.MAX_FILE_BYTES


def inventory(root, details=False):
    """Pinned packages as {(ecosystem, name, version): file}. With details=True return a dict with those packages and the
    manifests read, unreadable, read without any pin, and the lock files seen but not supported."""
    pk, read_ok, unreadable, no_pins, unsupported = {}, [], [], [], []
    has_package_json, has_npm_lock = [], False
    skips = Skips()
    for p, rel in walk(root, skips=skips, max_bytes=MANIFEST_MAX_BYTES):
        res = _parse(p, rel, pk)
        if res is not None:
            pins, readable = res
            (read_ok if readable else unreadable).append(rel)
            if readable and not pins:
                no_pins.append(rel)
        if p.name in UNSUPPORTED:
            unsupported.append(rel)
        if p.name == "package.json":
            has_package_json.append(rel)
        if p.name in {"package-lock.json", "npm-shrinkwrap.json", "yarn.lock", "pnpm-lock.yaml"}:
            has_npm_lock = True
    if not details:
        return pk
    if has_package_json and not has_npm_lock:
        unsupported.append("package.json without a lock file (versions are ranges, not pins)")
    big = [f for f in skips.large if is_manifest(f.rsplit("/", 1)[-1])]
    skips.large = big
    return {"packages": pk, "read": sorted(read_ok), "unreadable": sorted(unreadable), "without_pins": sorted(no_pins),
            "unsupported": sorted(set(unsupported)), "skip_notes": skips.notes()}


def osv_query(pk, timeout=20):
    keys = list(pk)
    out = {}
    for i in range(0, len(keys), 500):
        chunk = keys[i:i + 500]
        body = json.dumps({"queries": [{"package": {"ecosystem": e, "name": n}, "version": v} for e, n, v in chunk]}).encode()
        req = urllib.request.Request("https://api.osv.dev/v1/querybatch", data=body, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=timeout) as r:  # noqa: S310 fixed https URL
            res = json.loads(r.read())["results"]
        for k, rr in zip(chunk, res):
            ids = [v["id"] for v in rr.get("vulns", [])]
            if ids:
                out[k] = ids
    return out


def _short_list(items, n=8):
    return ", ".join(items[:n]) + (f" and {len(items) - n} more" if len(items) > n else "")


def scan(root, offline=None):
    inv = inventory(root, details=True)
    pk, unsupported = inv["packages"], inv["unsupported"]
    offline = is_offline(offline)
    res = {"packages": len(pk), "ecosystems": sorted({k[0] for k in pk}), "vulnerable": [], "checked": False, "notes": list(inv["skip_notes"]),
           "manifests_read": inv["read"], "manifests_unreadable": inv["unreadable"], "manifests_without_pins": inv["without_pins"],
           "manifests_not_supported": unsupported}
    if inv["unreadable"]:
        res["notes"].append("Could not parse: " + _short_list(inv["unreadable"]) + ". Packages in them are not checked.")
    if inv["without_pins"]:
        res["notes"].append("Read but no pinned versions found in: " + _short_list(inv["without_pins"]) + " (ranges, an empty file, or a layout this tool does not understand).")
    if unsupported:
        res["notes"].append("Seen but not read: " + ", ".join(unsupported[:8]) + ". Packages in them are not checked.")
    if not pk:
        res["notes"].append("No pinned dependencies found. Read: requirements*.txt (==), pyproject.toml and Pipfile pins, Pipfile.lock, poetry.lock, package-lock.json, yarn.lock, pnpm-lock.yaml.")
        return res
    if offline:
        res["notes"].append("Offline: advisories not checked. Run osv-scanner or pip-audit or npm audit.")
        return res
    try:
        v = osv_query(pk)
        res["checked"] = True
        res["vulnerable"] = [{"ecosystem": k[0], "name": k[1], "version": k[2], "advisories": ids[:5], "advisory_count": len(ids), "file": pk[k]} for k, ids in sorted(v.items())][:100]
        res["vulnerable_total"] = len(v)
        res["notes"].append("Advisory IDs only; severity (CVSS) is not retrieved here. Use osv-scanner for scores.")
    except Exception as e:  # network failure must not break the report
        res["notes"].append(f"OSV lookup failed ({type(e).__name__}); advisories not checked")
    res["evidence"] = "Paper 1: 81% vs 98% of repos had a high-severity advisory, confounded by snapshot age. Nearly every repo carries some."
    return res
