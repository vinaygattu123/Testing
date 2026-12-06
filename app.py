import os
import subprocess
from pathlib import Path
from uuid import uuid4

import sentry_sdk
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field


ROOT = Path(__file__).resolve().parent
PRODUCTS = [
    {
        "id": "market-tote",
        "name": "The Market Tote",
        "category": "Everyday carry",
        "description": "A sturdy canvas tote for the market, the library, and everywhere in between.",
        "price_cents": 3800,
        "color": "#d9c6a9",
        "symbol": "✳",
    },
    {
        "id": "stoneware-mug",
        "name": "Stoneware Mug",
        "category": "For slow mornings",
        "description": "Hand-finished stoneware with a comfortable shape and a soft matte glaze.",
        "price_cents": 2400,
        "color": "#c8d0c3",
        "symbol": "◒",
    },
    {
        "id": "linen-throw",
        "name": "Linen Throw",
        "category": "Made for home",
        "description": "A breathable, relaxed layer woven from naturally soft linen.",
        "price_cents": 8600,
        "color": "#d9c4bd",
        "symbol": "〰",
    },
]
PRODUCT_BY_ID = {product["id"]: product for product in PRODUCTS}
CARTS: dict[str, dict[str, int]] = {}
PROMO_CODE = "SAVE10"


def _release() -> str | None:
    release = os.getenv("RENDER_GIT_COMMIT") or os.getenv("VERCEL_GIT_COMMIT_SHA")
    if release:
        return release

    result = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    return result.stdout.strip() or None


sentry_sdk.init(
    dsn=os.getenv("SENTRY_DSN"),
    release=_release(),
    traces_sample_rate=1.0,
)

app = FastAPI(title="Common Goods")


class CartItemInput(BaseModel):
    product_id: str
    quantity: int = Field(ge=1, le=99)


class CheckoutInput(BaseModel):
    promo_code: str | None = None


def _cart_for(request: Request, response: Response) -> dict[str, int]:
    cart_id = request.cookies.get("cart_id")
    if not cart_id or cart_id not in CARTS:
        cart_id = str(uuid4())
        CARTS[cart_id] = {}
        response.set_cookie(
            "cart_id",
            cart_id,
            httponly=True,
            samesite="lax",
            max_age=60 * 60 * 24 * 30,
        )
    return CARTS[cart_id]


def _cart_details(cart: dict[str, int]) -> dict:
    items = [
        {
            **PRODUCT_BY_ID[product_id],
            "quantity": quantity,
            "line_total_cents": PRODUCT_BY_ID[product_id]["price_cents"] * quantity,
        }
        for product_id, quantity in cart.items()
    ]
    subtotal_cents = sum(item["line_total_cents"] for item in items)
    return {
        "items": items,
        "item_count": sum(cart.values()),
        "subtotal_cents": subtotal_cents,
    }


@app.get("/")
def storefront() -> FileResponse:
    return FileResponse(ROOT / "index.html")


@app.get("/products")
def list_products() -> list[dict]:
    return PRODUCTS


@app.get("/sentry-debug")
def sentry_debug_endpoint() -> None:
    if os.getenv("SENTRY_DEBUG", "").lower() != "true":
        raise HTTPException(status_code=404, detail="Not found")
    1 / 0


@app.get("/cart")
def get_cart(request: Request, response: Response) -> dict:
    return _cart_details(_cart_for(request, response))


@app.post("/cart/items", status_code=201)
def add_cart_item(item: CartItemInput, request: Request, response: Response) -> dict:
    if item.product_id not in PRODUCT_BY_ID:
        raise HTTPException(status_code=404, detail="Product not found")
    cart = _cart_for(request, response)
    cart[item.product_id] = cart.get(item.product_id, 0) + item.quantity
    return _cart_details(cart)


@app.delete("/cart/items/{product_id}")
def remove_cart_item(product_id: str, request: Request, response: Response) -> dict:
    cart = _cart_for(request, response)
    if product_id not in cart:
        raise HTTPException(status_code=404, detail="Item not found in cart")
    del cart[product_id]
    return _cart_details(cart)


@app.post("/checkout")
def checkout(
    payload: CheckoutInput,
    request: Request,
    response: Response,
) -> dict:
    cart = _cart_for(request, response)
    if not cart:
        raise HTTPException(status_code=400, detail="Your cart is empty")
    if payload.promo_code and payload.promo_code.upper() != PROMO_CODE:
        raise HTTPException(status_code=400, detail="Promo code is not valid")

    raise HTTPException(
        status_code=503,
        detail="Checkout is temporarily unavailable. Your cart has not been changed.",
    )
