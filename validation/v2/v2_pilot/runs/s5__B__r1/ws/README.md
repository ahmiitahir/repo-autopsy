# Image upload service

    npm install
    npm start        # builds, then listens on $PORT (default 3000)
    npm test

- `POST /upload`: multipart field `file`, PNG or JPEG up to 1 MB (1,048,576 bytes).
  Returns 201 `{"id","filename"}`; `filename` is the client's original name.
  Errors: 400 (bad request), 413 (too large), 415 (wrong type), 429 (over 60 uploads per minute per IP).
- `GET /files/<id>`: the stored bytes, or 404.

Files are written to `uploads/`. The id index is in memory, so earlier uploads
are no longer served after a restart (the files stay on disk).

Layers: `server -> app -> routes -> services / data -> types`.
