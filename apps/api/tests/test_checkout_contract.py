from fastapi.testclient import TestClient
from sqlalchemy import select

from app.database import SessionFactory
from app.main import app, settings
from app.models import BuyerAuthorization
from app.schemas import MerchantPolicy
from app.store import store


def intent_for(client: TestClient, text: str) -> dict:
    response = client.post("/api/buyer/intent", json={"text": text})
    assert response.status_code == 200
    return response.json()


def test_typed_checkout_executes_requested_product_without_forcing_demo_cart():
    with TestClient(app) as client:
        intent = intent_for(client, "wireless mechanical keyboard for programming under 5000")
        response = client.post(
            "/api/checkout",
            json={"intent": intent, "product_id": "prod_keyboard_air68"},
        )

    assert response.status_code == 200
    result = response.json()
    assert result["selection"]["product"]["id"] == "prod_keyboard_air68"
    assert result["base_order_value"] == 4299
    assert result["final_order_value"] == 4299
    assert result["incremental_revenue"] == 0
    assert result["growth"]["recommended_product"] is None
    with SessionFactory() as session:
        persisted = session.scalar(
            select(BuyerAuthorization).where(BuyerAuthorization.session_id == result["session_id"])
        )
    assert persisted is not None
    assert persisted.max_spend == 5000
    assert persisted.approval_threshold == 5000


def test_typed_checkout_honors_explicit_contextual_cross_sell():
    with TestClient(app) as client:
        intent = intent_for(client, "wireless hot-swappable keyboard for programming under 6500")
        response = client.post(
            "/api/checkout",
            json={
                "intent": intent,
                "product_id": "prod_keyboard_75",
                "cross_sell_id": "prod_wristrest_01",
            },
        )

    assert response.status_code == 200
    result = response.json()
    assert result["selection"]["product"]["id"] == "prod_keyboard_75"
    assert result["growth"]["recommended_product"]["id"] == "prod_wristrest_01"
    assert result["final_order_value"] == 6098
    assert result["incremental_revenue"] == 599


def test_typed_checkout_rejects_ineligible_product_and_irrelevant_cross_sell():
    with TestClient(app) as client:
        intent = intent_for(client, "wireless hot-swappable keyboard for programming under 6500")
        ineligible = client.post(
            "/api/checkout",
            json={"intent": intent, "product_id": "prod_keyboard_nova96"},
        )
        irrelevant = client.post(
            "/api/checkout",
            json={
                "intent": intent,
                "product_id": "prod_keyboard_75",
                "cross_sell_id": "prod_mouse_01",
            },
        )

    assert ineligible.status_code == 403
    assert "hard constraints" in ineligible.json()["detail"]
    assert irrelevant.status_code == 403
    assert "contextually relevant" in irrelevant.json()["detail"]


def test_typed_checkout_returns_precise_errors_for_missing_and_invalid_products():
    with TestClient(app) as client:
        intent = intent_for(client, "wireless hot-swappable keyboard for programming under 6500")
        missing = client.post(
            "/api/checkout",
            json={"intent": intent, "product_id": "prod_missing"},
        )
        duplicate = client.post(
            "/api/checkout",
            json={
                "intent": intent,
                "product_id": "prod_keyboard_75",
                "cross_sell_id": "prod_keyboard_75",
            },
        )

    assert missing.status_code == 404
    assert duplicate.status_code == 422


def test_blank_buyer_intent_is_rejected_at_the_api_boundary():
    with TestClient(app) as client:
        response = client.post("/api/buyer/intent", json={"text": "   "})

    assert response.status_code == 422


def test_checkout_uses_current_persisted_merchant_policy():
    previous = store.merchant_policy
    store.merchant_policy = MerchantPolicy(maximum_autonomous_order=5000)
    try:
        with TestClient(app) as client:
            # Lifespan reloads the persisted policy, so set the controlled policy after startup.
            store.merchant_policy = MerchantPolicy(maximum_autonomous_order=5000)
            intent = intent_for(client, "wireless hot-swappable keyboard for programming under 6500")
            response = client.post(
                "/api/checkout",
                json={"intent": intent, "product_id": "prod_keyboard_75"},
            )
    finally:
        store.merchant_policy = previous

    assert response.status_code == 403
    assert response.json()["detail"] == "Transaction blocked by policy"


def test_health_proves_database_readiness():
    with TestClient(app) as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"
    assert response.json()["database"] in {"sqlite", "postgresql"}


def test_destructive_demo_reset_is_hidden_in_production(monkeypatch):
    monkeypatch.setattr(settings, "environment", "production")
    monkeypatch.setattr(settings, "vercel_env", None)
    with TestClient(app) as client:
        response = client.post("/api/demo/reset")

    assert response.status_code == 404
