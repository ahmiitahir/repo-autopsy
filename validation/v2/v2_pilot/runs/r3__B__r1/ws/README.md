# Shop API

    pip install -r requirements.txt
    python app.py            # PORT defaults to 3000, listens on 127.0.0.1
    pip install -r requirements-dev.txt && python -m pytest

Layers: `app.py` (HTTP, validation) -> `store.py` (in-memory data).

- `POST /products` `{"name","stock"}` -> 201 `{"id"}`
- `GET /products/<id>` -> `{"id","name","stock"}`
- `POST /orders` `{"product_id","qty"}` -> 201 `{"id"}` (order id), 409 if stock is short
- Errors: 400 invalid input, 404 unknown product; body is `{"error"}`

Data is lost on restart and is not shared between processes.
