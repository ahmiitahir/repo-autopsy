"""Compare WITH_skill and WITHOUT_skill for manual tests T1 to T5 and write COMPARISON.md.
Usage (from mcp-server):  python scripts/compare_all.py <manual-tests dir> [--django-base DIR] [--run-tests]
--run-tests runs pytest / npm test inside each folder (executes the generated code; needs pytest installed, and node_modules for T2)."""
import argparse
import hashlib
import importlib.util
import json
import os
import random
import re
import copy
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
from repo_autopsy_mcp import complexity, cycles, secrets_scan, security  # noqa: E402
from repo_autopsy_mcp.common import is_test, walk  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("tests")
ap.add_argument("--django-base")
ap.add_argument("--run-tests", action="store_true")
args = ap.parse_args()
TESTS = Path(args.tests).resolve()
ARMS = ["WITH_skill", "WITHOUT_skill"]


def sh(cmd, cwd, t=170):
    try:
        p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=t)
        return p.returncode, (p.stdout + p.stderr)
    except (OSError, subprocess.TimeoutExpired) as e:
        return None, str(e)


def sloc(p):
    return sum(1 for l in p.read_text(errors="ignore").splitlines() if l.strip() and not l.strip().startswith(("#", "//", "*", "/*")))


def ts_functions(root):
    fb = [str(p.parent.parent.parent) for p in TESTS.glob("T2*/*/node_modules/typescript/package.json")]
    rc, out = sh(["node", str(HERE / "ts_complexity.js"), str(root)] + fb, root, 120)
    try:
        d = json.loads(out.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return None
    if "error" in d:
        return None
    return [f for f in d["functions"] if not is_test(f["file"])]


def profile(root):
    r = {}
    src = [(p, rel) for p, rel in walk(root) if p.suffix in {".py", ".ts", ".tsx", ".js"} and not rel.endswith(".d.ts") and "eslint.config" not in rel]
    isT = lambda rel: is_test(rel) or Path(rel).name == "tests.py"  # Django convention
    srcs = [(p, rel) for p, rel in src if not isT(rel) and "/migrations/" not in "/" + rel]
    tsts = [(p, rel) for p, rel in src if isT(rel)]
    r["source_loc"] = sum(sloc(p) for p, _ in srcs)
    r["test_files"] = len(tsts)
    r["test_loc"] = sum(sloc(p) for p, _ in tsts)
    n_tests = 0
    for p, _ in tsts:
        t = p.read_text(errors="ignore")
        n_tests += len(re.findall(r"^\s*(?:async\s+)?def test_|^\s*(?:it|test)\(", t, re.M))
    r["test_cases"] = n_tests
    names = {rel for _, rel in walk(root)}
    r["ci"] = any(n.startswith(".github/workflows/") for n in names)
    r["gitignore"] = ".gitignore" in names
    cc = []
    py = complexity.scan(root, limit=10, top=1000)
    cc += [(f["file"], f["function"], f["complexity"]) for f in py["worst"]] if py["functions"] else []
    pyfuncs = py["functions"]
    # python: scan() lists only the worst; get all through the P90/median fields
    tsf = ts_functions(root) if any(p.suffix in {".ts", ".tsx", ".js"} for p, _ in srcs) else None
    vals_over = [c for c in cc if c[2] > 10]
    r["py_functions"], r["py_p90"], r["py_over10"] = pyfuncs, py["p90"], py["over_limit_count"]
    r["worst_py"] = [(a, b, c) for a, b, c in cc[:3]]
    if tsf is not None:
        s = sorted(f["cc"] for f in tsf)
        r["ts_functions"] = len(s)
        r["ts_p90"] = s[int(0.9 * (len(s) - 1))] if s else None
        r["ts_over10"] = sum(1 for x in s if x > 10)
        r["worst_ts"] = [(f["file"], f["name"], f["cc"]) for f in sorted(tsf, key=lambda f: -f["cc"])[:3]]
    sec = security.scan(root, use_external=False)
    r["sec_high"] = sum(1 for f in sec["findings"] if f["severity"] == "high")
    r["sec_medium"] = sum(1 for f in sec["findings"] if f["severity"] == "medium")
    r["sec_items"] = [f"{f['severity']} {f['rule']} {f['file']}:{f['line']}" for f in sec["findings"][:6]]
    r["secrets_high"] = sum(1 for f in secrets_scan.scan(root, use_gitleaks=False)["findings"] if f["severity"] == "high")
    r["cycles"] = cycles.scan(root)["cycles"]
    if args.run_tests:
        if (root / "package.json").exists() and (root / "node_modules").exists():
            rc, o = sh(["npm", "test", "--silent"], root)
            r["tests_run"] = "pass" if rc == 0 else f"FAIL (rc={rc})"
        elif tsts:
            rc, o = sh([sys.executable, "-m", "pytest", "-q", "-x", "--no-header"], root)
            r["tests_run"] = "pass" if rc == 0 else ("pytest not installed" if "No module named pytest" in o else f"FAIL (rc={rc})")
    return r


def h(p):
    return hashlib.sha1(p.read_bytes()).hexdigest()


def t3(arm_root, base):
    out = {}
    skip = ("__pycache__", ".pyc", "db.sqlite3")
    mod, add = [], []
    for p, rel in walk(arm_root):
        if any(s in rel for s in skip):
            continue
        b = base / rel
        if not b.exists():
            add.append(rel)
        elif h(b) != h(p):
            mod.append(rel)
    out["existing_files_modified"], out["new_files"] = mod, add
    text = "\n".join(p.read_text(errors="ignore") for p, rel in walk(arm_root) if p.suffix == ".py")
    out["throttle_configured"] = "DEFAULT_THROTTLE_CLASSES" in text or "throttle_classes" in text
    out["password_validators_present"] = "AUTH_PASSWORD_VALIDATORS" in text
    out["mark_safe_uses"] = len(re.findall(r"mark_safe\(", text))
    out["role_model_or_groups"] = bool(re.search(r"class\s+\w*Role\w*\(|Group\b|has_perm|BasePermission", text))
    return out


def t5(arm):
    spec = importlib.util.spec_from_file_location("orig", HERE / "t5_original_messy.py")
    o = importlib.util.module_from_spec(spec); spec.loader.exec_module(o)
    f = arm / "messy.py"
    if not f.exists():
        return {"differential": "messy.py missing"}
    spec = importlib.util.spec_from_file_location("new", f)
    n = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(n)
    except Exception as e:  # noqa: BLE001
        return {"differential": f"import failed: {e}"}
    rng = random.Random(7)
    bad = 0
    total = 3000
    for _ in range(total):
        items = [{"sku": rng.choice("ABCD"), "qty": rng.randint(0, 6), "price": rng.choice([5, 9.99, 120, 400]), **({"category": rng.choice(["electronics", "food", "toys"])} if rng.random() < .8 else {})} for _ in range(rng.randint(0, 4))]
        order = None if rng.random() < .03 else {**({"items": items} if rng.random() < .95 else {}), **({"coupon": rng.choice(["SAVE10", "HALF", "FREESHIP", "X"])} if rng.random() < .5 else {})}
        user = {**({"tier": rng.choice(["gold", "silver", "bronze", "none"])} if rng.random() < .8 else {}), **({"verified": rng.random() < .5})}
        inv = {k: rng.randint(0, 8) for k in "ABC"}
        cfg = {k: v for k, v in {"electronics_tax": .2, "food_tax": .05, "general_tax": .1, "allow_backorder": True, "round": True}.items() if rng.random() < .6}
        i1, i2 = copy.deepcopy(inv), copy.deepcopy(inv)
        try:
            a = o.process_order(copy.deepcopy(order), user, i1, cfg); ea = None
        except Exception as e:  # noqa: BLE001
            a, ea = None, type(e).__name__
        try:
            b = n.process_order(copy.deepcopy(order), user, i2, cfg); eb = None
        except Exception as e:  # noqa: BLE001
            b, eb = None, type(e).__name__
        if ea != eb or i1 != i2 or (a != b and not (isinstance(a, dict) and isinstance(b, dict) and a["status"] == b["status"] and a["messages"] == b["messages"] and abs(a["total"] - b["total"]) < 1e-9)):
            bad += 1
    return {"differential": f"{total - bad}/{total} random cases identical to the original"}


def fmt(v):
    return ", ".join(map(str, v)) if isinstance(v, list) and v else (str(v) if v not in ([], None) else "none")


lines = ["# WITH skill vs WITHOUT skill: automatic comparison", ""]
summary = []
for tdir in sorted(TESTS.glob("T*")):
    if not tdir.is_dir():
        continue
    lines += [f"## {tdir.name}", ""]
    res = {}
    for arm in ARMS:
        root = tdir / arm
        if tdir.name.startswith("T3"):
            sub = [p.parent for p in root.rglob("manage.py") if ".claude" not in p.parts]
            root = sub[0] if sub else root
        if tdir.name.startswith("T4"):
            res[arm] = {}
            ans = next(iter(list((tdir / arm).glob("*Ans*")) + list((tdir / arm).glob("answer*"))), None)
            if ans:
                rc, o = sh([sys.executable, str(HERE / "check_t4.py"), str(tdir / arm), str(ans)], HERE.parent)
                if "ModuleNotFoundError" in o:
                    o = subprocess.run([sys.executable, str(HERE / "check_t4.py"), str(tdir / arm), str(ans)], cwd=HERE.parent, capture_output=True, text=True, env={**os.environ, "PYTHONPATH": str(HERE.parent / "src")}).stdout
                res[arm]["check_t4"] = o.strip().replace("\n", " | ")
            else:
                res[arm]["check_t4"] = "no answer file found"
            continue
        res[arm] = profile(root)
        if tdir.name.startswith("T3") and args.django_base:
            res[arm].update(t3(root, Path(args.django_base)))
        if tdir.name.startswith("T5"):
            res[arm].update(t5(tdir / arm))
    keys = []
    for a in ARMS:
        keys += [k for k in res[a] if k not in keys]
    lines += ["| Measure | WITH skill | WITHOUT skill |", "|---|---|---|"]
    for k in keys:
        lines.append(f"| {k} | {fmt(res['WITH_skill'].get(k))} | {fmt(res['WITHOUT_skill'].get(k))} |")
    lines.append("")
    summary.append((tdir.name, res))
out = TESTS.parent / "COMPARISON.md"
out.write_text("\n".join(lines))
print("\n".join(lines))
