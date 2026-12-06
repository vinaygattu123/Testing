import pytest
from fastapi.testclient import TestClient

import app as storefront_app


@pytest.fixture
def client():
    storefront_app.CARTS.clear()
    with TestClient(storefront_app.app) as test_client:
        yield test_client
    storefront_app.CARTS.clear()


def test_product_catalog_is_available(client):
    response = client.get("/products")

    assert response.status_code == 200
    products = response.json()
    assert len(products) == 3
    assert products[0]["id"] == "market-tote"


def test_storefront_is_served(client):
    response = client.get("/")

    assert response.status_code == 200
    assert "Everyday, considered." in response.text


def test_sentry_debug_endpoint_is_disabled_by_default(client, monkeypatch):
    monkeypatch.delenv("SENTRY_DEBUG", raising=False)

    response = client.get("/sentry-debug")

    assert response.status_code == 404


def test_sentry_debug_endpoint_raises_when_opted_in(client, monkeypatch):
    monkeypatch.setenv("SENTRY_DEBUG", "true")
    non_raising_client = TestClient(storefront_app.app, raise_server_exceptions=False)

    response = non_raising_client.get("/sentry-debug")

    assert response.status_code == 500


def test_checkout_is_unavailable_and_preserves_cart(client):
    add_response = client.post(
        "/cart/items",
        json={"product_id": "market-tote", "quantity": 2},
    )

    assert add_response.status_code == 201
    assert add_response.json()["subtotal_cents"] == 7600

    checkout_response = client.post("/checkout", json={"promo_code": "save10"})

    assert checkout_response.status_code == 503
    assert checkout_response.json()["detail"] == (
        "Checkout is temporarily unavailable. Your cart has not been changed."
    )
    cart = client.get("/cart").json()
    assert cart["item_count"] == 2
    assert cart["subtotal_cents"] == 7600


@pytest.mark.parametrize(
    ("path", "payload", "expected_status"),
    [
        ("/checkout", {}, 400),
        ("/checkout", {"promo_code": "NOTREAL"}, 400),
        ("/cart/items", {"product_id": "missing", "quantity": 1}, 404),
        ("/cart/items", {"product_id": "market-tote", "quantity": 0}, 422),
    ],
)
def test_invalid_checkout_and_cart_requests_return_client_errors(
    client, path, payload, expected_status
):
    response = client.post(path, json=payload)

    assert response.status_code == expected_status
