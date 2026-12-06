import io
import os
import re
import shutil
import tarfile
import tempfile

from flask import Flask, Response, abort, jsonify, request
from werkzeug.utils import safe_join

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")

MAX_UPLOAD_BYTES = 50 * 1024 * 1024        # compressed body
MAX_EXTRACTED_BYTES = 200 * 1024 * 1024    # total uncompressed size
MAX_MEMBERS = 10000

NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,99}$")

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD_BYTES

os.makedirs(DATA_DIR, exist_ok=True)


def error(msg, status):
    return jsonify({"error": msg}), status


@app.errorhandler(413)
def too_large(_e):
    return error("upload too large", 413)


@app.errorhandler(404)
def not_found(_e):
    return error("not found", 404)


def safe_extract(tar, dest):
    """Extract only regular files and directories, confined to dest."""
    dest_real = os.path.realpath(dest)
    total = 0
    count = 0
    for member in tar:
        count += 1
        if count > MAX_MEMBERS:
            raise ValueError("too many entries")
        if not (member.isreg() or member.isdir()):
            raise ValueError("unsupported entry type: %s" % member.name)
        target = os.path.realpath(os.path.join(dest_real, member.name))
        if target != dest_real and not target.startswith(dest_real + os.sep):
            raise ValueError("illegal path in archive")
        if target == dest_real:
            continue
        if member.isdir():
            os.makedirs(target, exist_ok=True)
            continue
        total += member.size
        if total > MAX_EXTRACTED_BYTES:
            raise ValueError("archive too large when extracted")
        os.makedirs(os.path.dirname(target), exist_ok=True)
        src = tar.extractfile(member)
        with open(target, "wb") as out:
            shutil.copyfileobj(src, out)


@app.post("/packages")
def upload_package():
    name = request.args.get("name", "")
    if not NAME_RE.match(name) or name in (".", ".."):
        return error("invalid package name", 400)

    body = request.get_data()
    if not body:
        return error("empty body", 400)

    tmp = tempfile.mkdtemp(prefix=".upload-", dir=DATA_DIR)
    try:
        try:
            with tarfile.open(fileobj=io.BytesIO(body), mode="r:gz") as tar:
                safe_extract(tar, tmp)
        except (tarfile.TarError, OSError, EOFError, ValueError) as exc:
            return error("invalid archive: %s" % exc, 400)

        final = os.path.join(DATA_DIR, name)
        if os.path.lexists(final):
            shutil.rmtree(final)
        os.rename(tmp, final)
        tmp = None
    finally:
        if tmp:
            shutil.rmtree(tmp, ignore_errors=True)

    return jsonify({"name": name}), 201


@app.get("/packages/<name>/files/<path:subpath>")
def get_file(name, subpath):
    if not NAME_RE.match(name):
        abort(404)
    pkg_dir = os.path.join(DATA_DIR, name)
    full = safe_join(pkg_dir, subpath)
    if full is None or not os.path.isfile(full) or os.path.islink(full):
        abort(404)
    real = os.path.realpath(full)
    if not real.startswith(os.path.realpath(pkg_dir) + os.sep):
        abort(404)
    with open(real, "rb") as f:
        data = f.read()
    return Response(data.decode("utf-8", errors="replace"),
                    mimetype="text/plain", content_type="text/plain; charset=utf-8")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "3000")))
