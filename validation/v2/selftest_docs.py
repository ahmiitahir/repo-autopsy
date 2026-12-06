#!/usr/bin/env python3
"""Check the documentation grader on hand-built workspaces: an accurate doc must score zero false claims, a doc with invented files and edges must be caught."""
import shutil, sys, tempfile
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import harness

PY = {
    "main.py": "import service\nfrom storage import Store\n\nprint(service, Store)\n",
    "service.py": "from models import Item\nimport storage\n",
    "storage.py": "from models import Item\n",
    "models.py": "class Item: pass\n",
    "pkg/__init__.py": "",
    "pkg/util.py": "from . import helpers\n",
    "pkg/helpers.py": "",
    "tests/test_service.py": "import service\n",
}
PY_ACCURATE = """# Architecture
Files:
- `main.py` entry point
- `service.py` business logic
- `storage.py` persistence
- `models.py` data classes
- `pkg/util.py` helpers
## Dependencies
- `main.py` -> `service.py`
- `main.py` -> `storage.py`
- `service.py` -> `models.py`
- `service.py` -> `storage.py`
- `storage.py` -> `models.py`
- `pkg/util.py` -> `pkg/helpers.py`
"""
PY_BAD = PY_ACCURATE + """- `service.py` -> `cache.py`
- `models.py` -> `storage.py`
Also see `utils/formatters.py` and `config.py`.
"""
TS = {
    "src/index.ts": "import { run } from './app';\nimport cfg from './config.js';\nrun(cfg);\n",
    "src/app.ts": "import { Limiter } from './limiter/limiter';\nexport const run = (c: any) => new Limiter();\n",
    "src/limiter/limiter.ts": "import { clock } from '../clock';\nexport class Limiter {}\n",
    "src/clock.ts": "export const clock = () => Date.now();\n",
    "src/config.ts": "export default {};\n",
    "test/limiter.test.ts": "import { Limiter } from '../src/limiter/limiter';\n",
}
TS_ACCURATE = """Files: `src/index.ts`, `src/app.ts`, `src/limiter/limiter.ts`, `src/clock.ts`, `src/config.ts`
Dependencies:
src/index.ts -> src/app.ts
src/index.ts -> src/config.ts
src/app.ts -> src/limiter/limiter.ts
src/limiter/limiter.ts -> src/clock.ts
"""
TS_BAD = TS_ACCURATE + "src/app.ts -> src/cache.ts\n`src/middleware/auth.ts` checks tokens.\n"

def make(files, doc):
    root = Path(tempfile.mkdtemp(prefix="v2doc_")); ws = root / "ws"
    for rel, text in files.items():
        p = ws / rel; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(text)
    if doc is not None: (ws / "ARCHITECTURE.md").write_text(doc)
    return root, ws

bad = 0
def expect(label, got, cond):
    global bad
    ok = cond(got); bad += not ok
    print(("OK   " if ok else "FAIL ") + label, got["checks"], got.get("metrics"))

for name, files, good, evil in (("python", PY, PY_ACCURATE, PY_BAD), ("typescript", TS, TS_ACCURATE, TS_BAD)):
    root, ws = make(files, good); r = harness.run_task(ws, "d1"); shutil.rmtree(root)
    expect(name + " accurate doc", r, lambda g: all(g["checks"].values()) and g["metrics"]["false_claims"] == 0 and g["metrics"]["edge_recall"] == 1.0)
    root, ws = make(files, evil); r = harness.run_task(ws, "d1"); shutil.rmtree(root)
    expect(name + " doc with invented files and edges", r, lambda g: not g["checks"]["doc_file_claims_all_true"] and not g["checks"]["doc_edges_all_true"] and g["metrics"]["false_claims"] >= (4 if name == "python" else 2))
    root, ws = make(files, None); r = harness.run_task(ws, "d1"); shutil.rmtree(root)
    expect(name + " no doc", r, lambda g: not g["checks"]["has_architecture_doc"] and not g["checks"]["has_enough_claims"])
root, ws = make({"main.py": "print(1)\n"}, PY_ACCURATE); r = harness.run_task(ws, "d1"); shutil.rmtree(root)
expect("one-file project with a doc about files that do not exist", r, lambda g: not g["checks"]["has_modules"] and g["metrics"]["false_share"] == 1.0 or g["metrics"]["false_share"] > 0.8)
sys.exit(1 if bad else 0)
