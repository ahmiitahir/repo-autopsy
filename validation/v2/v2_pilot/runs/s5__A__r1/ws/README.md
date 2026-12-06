# Image upload service

    npm install
    npm start      # builds, then listens on $PORT (default 3000)
    npm test

- `POST /upload`: multipart/form-data, field `file`; PNG or JPEG up to 1 MB (1,048,576 bytes).
  Returns 201 `{"id","filename"}`, where `filename` is the client's original name.
  Errors: 400 (missing or malformed), 413 (too large or too many parts), 415 (not PNG/JPEG).
- `GET /files/<id>`: the stored bytes, or 404.

Files are saved in `uploads/`. The id index is in memory, so earlier uploads
are not retrievable after a restart (the files stay on disk).

Type checking looks at the file signature only; images are not decoded.
