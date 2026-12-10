"""Shared helpers: path safety, file walking, optional external tools."""
import os
import re
import shutil
import stat
import subprocess
from pathlib import Path

EXCLUDE_DIRS = {
    ".git", "node_modules", "venv", ".venv", "env", "dist", "build", ".next",
    "__pycache__", "vendor", "coverage", ".turbo", ".cache", "target", "out",
    ".mypy_cache", ".pytest_cache", ".tox", "site-packages", ".idea", ".vscode", ".claude",
}
LANG_EXT = {
    ".py": "python",
    ".js": "javascript", ".jsx": "javascript", ".mjs": "javascript", ".cjs": "javascript",
    ".ts": "typescript", ".tsx": "typescript",
}
MAX_FILE_BYTES = 1_000_000
MAX_FILES = 20_000


def env_true(name):
    """True for 1, true, yes or on (any case). Unset, empty, 0, false and no are False."""
    return os.environ.get(name, "").strip().lower() in {"1", "true", "yes", "on"}


def is_offline(flag=None):
    """Network is off when the tool argument asks for it or REPO_AUTOPSY_OFFLINE is set. The environment variable is a
    server-level switch, so a tool argument of False cannot turn the network back on."""
    return bool(flag) or env_true("REPO_AUTOPSY_OFFLINE")


def _home():
    return Path.home().resolve()


class Skips:
    """What a walk did not visit, so a checker can say so instead of looking complete."""

    def __init__(self):
        self.large = []
        self.special = []
        self.over_limit = 0

    def notes(self):
        out = []
        if self.large:
            n = len(self.large)
            names = ", ".join(self.large[:5]) + (f" and {n - 5} more" if n > 5 else "")
            out.append(f"{n} file{'s' if n != 1 else ''} over {MAX_FILE_BYTES // 1_000_000} MB not scanned: {names}")
        if self.special:
            n = len(self.special)
            names = ", ".join(self.special[:5]) + (f" and {n - 5} more" if n > 5 else "")
            out.append(f"{n} special file{'s' if n != 1 else ''} (named pipe, socket or device) not read: {names}")
        if self.over_limit:
            out.append(f"{self.over_limit} files not scanned: the {MAX_FILES}-file limit was reached; run the check on a subfolder to cover the rest")
        return out


def _clean_path_text(path):
    """The path as typed, without surrounding whitespace or one pair of matching quotes (pasted from a shell or a file manager)."""
    s = str(path).strip()
    if len(s) >= 2 and s[0] == s[-1] and s[0] in "\"'":
        s = s[1:-1].strip()
    return s


def _shown(path, limit=100):
    """The path as typed, cut to limit characters, for use in an error message."""
    s = str(path)
    return s if len(s) <= limit else s[:limit] + "..."


def _absolute_path_text(path):
    """The typed path as an absolute path string, or a ValueError saying what is wrong with it."""
    if path is None or not str(path).strip():
        raise ValueError("path is empty: pass the absolute path of the project folder")
    s = _clean_path_text(path)
    if "\x00" in s:
        raise ValueError("path contains a NUL character; pass the plain folder path")
    m = re.match(r"^([A-Za-z][A-Za-z0-9+.-]+)://", s)
    if m:
        raise ValueError(f"path looks like a URL ({m.group(1)}://); pass a folder path on this machine")
    s = os.path.expanduser(s)
    if not os.path.isabs(s):
        raise ValueError(f"path must be absolute, got '{_shown(path)}'; pass the full folder path, for example /home/me/project or C:\\Users\\me\\project")
    return s


def _check_allowed(p):
    roots = [r for r in os.environ.get("REPO_AUTOPSY_ROOTS", "").split(os.pathsep) if r]
    if roots:
        if not any(p == Path(r).resolve() or Path(r).resolve() in p.parents for r in roots):
            raise PermissionError("path is outside REPO_AUTOPSY_ROOTS")
    elif p == p.parent or p == _home():
        raise PermissionError("refusing to scan a home folder or filesystem root; pass a project folder or set REPO_AUTOPSY_ROOTS to allow it")


def resolve_project(path):
    """Return the resolved project directory. Optional allow-list: REPO_AUTOPSY_ROOTS (os.pathsep separated).
    Without an allow-list, an empty path, a home folder and a filesystem root are refused.
    The allow-list is checked before the folder is looked at, so a path outside it never reveals whether it exists."""
    p = Path(_absolute_path_text(path)).resolve()
    _check_allowed(p)
    try:
        is_file, is_dir = p.is_file(), p.is_dir()
    except OSError as e:
        raise ValueError(f"path cannot be read ({e.strerror or type(e).__name__}): {_shown(path)}") from e
    if is_file:
        raise ValueError(f"path is a file, not a folder: {_shown(path)}; pass the project folder")
    if not is_dir:
        raise ValueError(f"folder does not exist: {_shown(path)}")
    return p


def _scannable(p, root, exts, size_limit, skips):
    """The relative posix path when the entry should be scanned, else None (recording in skips why a file was left out)."""
    if p.is_symlink() or (exts and p.suffix.lower() not in exts):
        return None
    try:
        st = p.stat()
    except OSError:
        return None
    rel = p.relative_to(root).as_posix()
    if not stat.S_ISREG(st.st_mode):  # a named pipe would block forever when opened
        if skips is not None:
            skips.special.append(rel)
        return None
    if st.st_size > size_limit:
        if skips is not None:
            skips.large.append(rel)
        return None
    return rel


def walk(root, exts=None, skips=None, max_bytes=None):
    """Yield (Path, relative posix path), skipping excluded directories, large files, symlinks and special files (named pipes, sockets).
    Pass a Skips object to learn which files were left out because of size, type or because MAX_FILES was reached.
    max_bytes replaces MAX_FILE_BYTES for this walk (lock files can be bigger than source files)."""
    root = Path(root)
    size_limit = MAX_FILE_BYTES if max_bytes is None else max_bytes
    n = 0
    for dp, dn, fn in os.walk(root, followlinks=False):
        dn[:] = [d for d in dn if d not in EXCLUDE_DIRS]
        for f in fn:
            p = Path(dp) / f
            rel = _scannable(p, root, exts, size_limit, skips)
            if rel is None:
                continue
            n += 1
            if n > MAX_FILES:
                if skips is None:
                    return
                skips.over_limit += 1
                continue
            yield p, rel


def read(p):
    """File text as UTF-8; a byte-order mark is dropped (Windows editors add one) and bad bytes are ignored."""
    try:
        if not stat.S_ISREG(os.stat(p).st_mode):
            return ""
        return Path(p).read_text(encoding="utf-8-sig", errors="ignore")
    except OSError:
        return ""


def which(tool):
    return shutil.which(tool)


def run_tool(cmd, cwd, timeout=120):
    """Run an external tool without a shell. Returns (returncode, stdout) or (None, reason).
    The reason is "timeout" for a timeout, otherwise the OS error text."""
    try:
        r = subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True, timeout=timeout, shell=False)
        return r.returncode, r.stdout
    except subprocess.TimeoutExpired:
        return None, "timeout"
    except OSError as e:
        return None, str(e)


def tool_failure_note(tool, reason, timeout):
    """One-line note for run_tool's (None, reason) result."""
    if reason == "timeout":
        return f"{tool} timed out after {timeout} s; its findings are missing"
    return f"{tool} could not be started: {reason}"


def rel_to_root(filename, root):
    """Normalize a path printed by an external tool to a posix path relative to the project root."""
    f = str(filename).replace("\\", "/")
    r = Path(root).as_posix().rstrip("/") + "/"
    if f.startswith(r):
        f = f[len(r):]
    while f.startswith("./"):
        f = f[2:]
    return f


# "demo", "demos", "sample" and "samples" were dropped in 0.2.4b: an application module can plausibly carry those names.
LOW_SIGNAL_DIRS = {"docs", "doc", "examples", "example", "benchmarks", "benchmark"}
MINIFIED_NAME = re.compile(r"(?:[.\-]min|\.bundle)\.(?:js|jsx|mjs|cjs|ts|tsx|css)$", re.I)


def is_low_signal(rel):
    """Documentation, examples, demos, benchmarks and minified or bundled files. Scanned only when the caller asks for them (0.2.4)."""
    parts = rel.split("/")
    return any(p.lower() in LOW_SIGNAL_DIRS for p in parts[:-1]) or bool(MINIFIED_NAME.search(parts[-1]))


def in_excluded_dir(rel):
    return any(part in EXCLUDE_DIRS for part in rel.split("/")[:-1])


def is_test(rel):
    parts = [p.lower() for p in rel.split("/")]
    name = parts[-1]
    return (any(p in {"test", "tests", "__tests__", "spec", "specs", "e2e", "cypress"} for p in parts[:-1])
            or name.startswith("test_") or name.endswith("_test.py")
            or ".test." in name or ".spec." in name or name in {"conftest.py"})
