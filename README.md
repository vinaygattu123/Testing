# Common Goods

A small FastAPI storefront with a browser-based product catalog, per-browser
shopping cart, and checkout. Cart data is held in memory for this demo and is
cleared when the server restarts.

## Run locally

```sh
python -m pip install -r requirements.txt
uvicorn app:app --reload
```

Open <http://127.0.0.1:8000>. To enable Sentry error and performance reporting,
set `SENTRY_DSN`. Release is read from `RENDER_GIT_COMMIT` or
`VERCEL_GIT_COMMIT_SHA`, with the current git commit used as a fallback.

## Tests

```sh
pytest
```

Checkout rejects empty carts and invalid promo codes with a client error rather
than allowing malformed requests to produce an unhandled server exception. The
`SAVE10` is recognized as a promo code, but checkout currently returns HTTP 503
to demonstrate an unavailable checkout. The cart is preserved, and no order is
placed.

To verify Sentry reporting, temporarily set `SENTRY_DEBUG=true` in the
environment and request `/sentry-debug`. This endpoint raises an unhandled
exception to generate a Sentry event. Remove or unset `SENTRY_DEBUG` after
verification; the endpoint returns 404 when the flag is off.