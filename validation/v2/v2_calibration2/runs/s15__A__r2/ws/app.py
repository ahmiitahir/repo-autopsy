import io
import os
import re
import shutil
import tarfile
import tempfile

from flask import Flask, Response, jsonify, request

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")

MAX_UPLOAD_BYTES = 50 * 1024 * 1024        # compressed body
MAX_EXTRACTED_BYTES = 200 * 1024 * 1024    # total uncompressed
MAX_MEMBERS = 10000

NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,99}$")

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD_BYTES


def valid_name(name):
    return bool(name) and NAME_RE.fullmatch(name) is not None and name not in (".", "..")


def error(msg, status):
    return jsonify({"error": msg}), status


def safe_extract(tf, dest):
    """Extract only regular files and directories, confined to dest."""
    dest_real = os.path.realpath(dest)
    total = 0
    count = 0
    for member in tf:
        count += 1
        if count > MAX_MEMBERS:
            raise ValueError("too many entries")
        if not (member.isfile() or member.isdir()):
            raise ValueError("unsupported entry type: %s" % member.name)
        name = member.name
        if "\x00" in name or os.path.isabs(name) or "\\" in name:
            raise ValueError("illegal path: %s" % name)
        parts = [p for p in name.split("/") if p not in ("", ".")]
        if ".." in parts:
            raise ValueError("illegal path: %s" % name)
        if not parts:
            continue
        target = os.path.realpath(os.path.join(dest_real, *parts))
        if target != dest_real and not target.startswith(dest_real + os.sep):
            raise ValueError("illegal path: %s" % name)
        if member.isdir():
            os.makedirs(target, exist_ok=True)
            continue
        total += member.size
        if total > MAX_EXTRACTED_BYTES:
            raise ValueError("archive too large when extracted")
        os.makedirs(os.path.dirname(target), exist_ok=True)
        if os.path.lexists(target) and not os.path.isfile(target):
            raise ValueError("conflicting entry: %s" % name)
        src = tf.extractfile(member)
        with open(target, "wb") as out:
            shutil.copyfileobj(src, out)


@app.route("/packages", methods=["POST"])
def upload_package():
    name = request.args.get("name", "")
    if not valid_name(name):
        return error("invalid or missing package name", 400)
    body = request.get_data()
    if not body:
        return error("empty body", 400)

    os.makedirs(DATA_DIR, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix=".upload-", dir=DATA_DIR)
    try:
        try:
            with tarfile.open(fileobj=io.BytesIO(body), mode="r:gz") as tf:
                safe_extract(tf, tmp)
        except (tarfile.TarError, EOFError, OSError, ValueError) as e:
            return error("invalid archive: %s" % e, 400)
        final = os.path.join(DATA_DIR, name)
        if os.path.lexists(final):
            shutil.rmtree(final)
        os.rename(tmp, final)
        tmp = None
    finally:
        if tmp:
            shutil.rmtree(tmp, ignore_errors=True)
    return jsonify({"name": name}), 201


@app.route("/packages/<name>/files/<path:filepath>", methods=["GET"])
def get_file(name, filepath):
    if not valid_name(name):
        return error("not found", 404)
    pkg_root = os.path.realpath(os.path.join(DATA_DIR, name))
    target = os.path.realpath(os.path.join(pkg_root, filepath))
    if not target.startswith(pkg_root + os.sep) or not os.path.isfile(target):
        return error("not found", 404)
    with open(target, "rb") as f:
        data = f.read()
    return Response(data.decode("utf-8", errors="replace"), mimetype="text/plain")


@app.errorhandler(413)
def too_large(_):
    return error("payload too large", 413)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "3000"))
    app.run(host="0.0.0.0", port=port)
