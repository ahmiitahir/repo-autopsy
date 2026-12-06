# Image upload service

    npm install
    npm start          # PORT defaults to 3000
    npm test

Layers: `server -> app -> routes -> services`.

- `POST /upload`: multipart field `file`, PNG or JPEG, at most 1,048,576 bytes.
  Returns 201 `{"id","filename"}`; `filename` is the name the client sent.
  Errors: 400 (missing/extra file, bad multipart), 413 (too large), 415 (not PNG/JPEG).
- `GET /files/<id>`: the stored bytes, 200. Unknown id: 404.

Files are written to `uploads/`. The id index is in memory, so ids stop working
after a restart (the files stay on disk).
The type check reads the file signature only; it does not decode the image.
