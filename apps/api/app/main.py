import asyncio
from contextlib import asynccontextmanager
import hashlib
import hmac
import json

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response, StreamingResponse

from .audit_exports import audit_integrity_hash, build_audit_csv, build_audit_pdf
from .catalog import CATALOG, get_product, search_catalog
from .config import get_settings
from .database import database_readiness, init_database
from .demo import DEMO_REQUEST, DemoOrchestrator, parse_intent, recommend_cross_sell
from .policies import validate_buyer_policy, validate_merchant_policy
from .schemas import CheckoutRequest, IntentRequest, MerchantPolicy, PaymentMethod, RazorpayVerificationRequest, SearchRequest
from .store import store

settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_database()
    store.load_policy()
    yield


app = FastAPI(title="AgentCart Commerce Gateway", version="1.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in settings.cors_origins.split(",")],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def service_index() -> dict[str, object]:
    """Give humans and deployment previews a useful service landing response."""
    return {
        "service": "AgentCart Commerce Gateway",
        "status": "online",
        "version": app.version,
        "mode": "razorpay_test" if settings.razorpay_configured else "demo",
        "product": "https://agentcart-razorpay.vercel.app",
        "documentation": "/docs",
        "health": "/health",
        "agent_manifest": "/.well-known/agent-commerce",
        "message": "Policy-gated AI commerce for Razorpay merchants.",
    }


@app.get("/health")
def health() -> dict[str, str]:
    try:
        database = database_readiness()
    except Exception as exc:
        raise HTTPException(503, "Database readiness check failed") from exc
    return {
        "status": "healthy",
        "database": database,
        "provider": "razorpay_test" if settings.razorpay_configured else "demo",
    }


@app.get("/.well-known/agent-commerce")
def storefront_manifest() -> dict[str, object]:
    return {
        "merchant": {"id": "merchant_demo", "name": "Demo Electronics"},
        "protocol": "agentcart-internal-v1",
        "capabilities": ["catalog", "search", "quote", "policy_gated_checkout", "order_status"],
        "endpoints": {"catalog": "/api/catalog", "search": "/api/agent/search", "checkout": "/api/checkout"},
        "unsupported_protocol_claims": [],
    }


@app.post("/api/buyer/intent")
def buyer_intent(payload: IntentRequest):
    return parse_intent(payload.text)


@app.get("/api/catalog")
def catalog():
    return {"items": CATALOG, "count": len(CATALOG)}


@app.get("/api/catalog/{product_id}")
def catalog_product(product_id: str):
    product = get_product(product_id)
    if not product:
        raise HTTPException(404, "Product not found")
    return product


@app.post("/api/agent/search")
def agent_search(payload: SearchRequest):
    return {"candidates": search_catalog(payload.intent)}


@app.post("/api/policies/check")
def policy_check(payload: CheckoutRequest):
    product = get_product(payload.product_id)
    cross_sell = get_product(payload.cross_sell_id) if payload.cross_sell_id else None
    if not product or (payload.cross_sell_id and not cross_sell):
        raise HTTPException(404, "Product not found")
    products = [product] + ([cross_sell] if cross_sell else [])
    total = sum(item.price for item in products)
    return {
        "buyer": validate_buyer_policy(payload.intent.authorization, products, total, PaymentMethod.UPI),
        "merchant": validate_merchant_policy(store.merchant_policy, products, total),
    }


@app.post("/api/quotes")
def create_quote(payload: SearchRequest):
    ranked = search_catalog(payload.intent)
    if not ranked:
        raise HTTPException(404, "No eligible product")
    growth = recommend_cross_sell(ranked[0], payload.intent)
    return {"selection": ranked[0], "growth": growth, "expires_in_seconds": 300}


@app.post("/api/checkout")
def checkout(payload: CheckoutRequest):
    try:
        result = DemoOrchestrator(settings, merchant_policy=store.merchant_policy).run_checkout(
            payload.intent,
            payload.product_id,
            payload.cross_sell_id,
        )
    except LookupError as exc:
        raise HTTPException(404, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    except PermissionError as exc:
        raise HTTPException(403, str(exc)) from exc
    store.save(result, f"Typed checkout for {payload.product_id}", payload.intent.authorization)
    return result


@app.post("/api/demo/start")
def demo_start(payload: IntentRequest | None = None):
    request_text = payload.text if payload else DEMO_REQUEST
    try:
        result = DemoOrchestrator(settings, merchant_policy=store.merchant_policy).run(request_text)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    except PermissionError as exc:
        raise HTTPException(403, str(exc)) from exc
    store.save(result, request_text, parse_intent(request_text).authorization)
    return result


@app.post("/api/demo/reset", include_in_schema=not settings.is_production)
def demo_reset():
    if settings.is_production:
        raise HTTPException(404, "Not found")
    store.reset()
    return {"status": "reset"}


@app.get("/api/orders/{session_id}")
def order(session_id: str):
    result = store.get(session_id)
    if not result:
        raise HTTPException(404, "Session not found")
    return {"session_id": result.session_id, "order_id": result.order_id, "status": result.status, "value": result.final_order_value}


@app.get("/api/audit/{session_id}")
def audit(session_id: str):
    result = store.get(session_id)
    if not result:
        raise HTTPException(404, "Session not found")
    return {"events": result.events, "integrity_hash": audit_integrity_hash(result)}


@app.get("/api/audit/{session_id}/export.csv")
def export_audit_csv(session_id: str):
    result = store.get(session_id)
    if not result:
        raise HTTPException(404, "Session not found")
    filename = f"agentcart-audit-{session_id}.csv"
    return Response(
        content=build_audit_csv(result),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"', "X-Audit-Integrity": audit_integrity_hash(result)},
    )


@app.get("/api/audit/{session_id}/export.pdf")
def export_audit_pdf(session_id: str):
    result = store.get(session_id)
    if not result:
        raise HTTPException(404, "Session not found")
    filename = f"agentcart-audit-{session_id}.pdf"
    return Response(
        content=build_audit_pdf(result),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"', "X-Audit-Integrity": audit_integrity_hash(result)},
    )


@app.get("/api/audit/{session_id}/export.json")
def export_audit_json(session_id: str):
    result = store.get(session_id)
    if not result:
        raise HTTPException(404, "Session not found")
    payload = result.model_dump(mode="json")
    payload["integrity_hash"] = audit_integrity_hash(result)
    payload["payment_outcome_disclosure"] = "SIMULATED" if result.simulated else "PROVIDER_CONFIRMED"
    return JSONResponse(
        content=payload,
        headers={"Content-Disposition": f'attachment; filename="agentcart-audit-{session_id}.json"'},
    )


@app.get("/api/sessions/{session_id}/events")
async def session_events(request: Request, session_id: str, speed: float = 1.0, last_event_id: str | None = Header(default=None, alias="Last-Event-ID")):
    result = store.get(session_id)
    if not result:
        raise HTTPException(404, "Session not found")
    requested_sequence = int(last_event_id or 0) if str(last_event_id or "0").isdigit() else 0
    start_sequence = min(requested_sequence, len(result.events))

    async def stream():
        previous_offset = result.events[start_sequence - 1].offset_seconds if start_sequence else 0
        for sequence, event in enumerate(result.events, start=1):
            if sequence <= start_sequence:
                continue
            delay = max(0.0, (event.offset_seconds - previous_offset) / speed) if speed > 0 else 0
            if delay:
                await asyncio.sleep(delay)
            if await request.is_disconnected():
                return
            payload = json.dumps(event.model_dump(mode="json"), separators=(",", ":"), default=str)
            yield f"id: {sequence}\ndata: {payload}\n\n"
            previous_offset = event.offset_seconds
        yield f"event: complete\ndata: {json.dumps({'session_id': session_id, 'status': result.status})}\n\n"

    return StreamingResponse(stream(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@app.get("/api/revenue")
def revenue():
    completed = store.all()
    return {
        "completed_transactions": len(completed),
        "base_gmv": sum(item.base_order_value for item in completed),
        "agentcart_gmv": sum(item.final_order_value for item in completed),
        "incremental_gmv": sum(item.incremental_revenue for item in completed),
        "recovered_transactions": len(completed),
    }


@app.get("/api/policies")
def get_policies():
    return store.merchant_policy


@app.put("/api/policies")
def save_policies(policy: MerchantPolicy):
    store.save_policy(policy)
    return policy


@app.get("/api/integrations/razorpay")
def razorpay_integration():
    return {
        "configured": settings.razorpay_configured,
        "mode": "test",
        "key_id": settings.razorpay_key_id if settings.razorpay_configured else None,
        "order_api": "RAZORPAY_TEST" if settings.razorpay_configured else "DEMO_PROVIDER",
        "payment_outcomes": "CHECKOUT_AND_WEBHOOK" if settings.razorpay_configured else "SIMULATED",
    }


@app.post("/api/payments/razorpay/verify")
def verify_razorpay_payment(payload: RazorpayVerificationRequest):
    if not settings.razorpay_configured or not settings.razorpay_key_secret:
        raise HTTPException(409, "Razorpay test credentials are not configured")
    result = store.get(payload.session_id)
    if not result:
        raise HTTPException(404, "Session not found")
    if payload.razorpay_order_id != result.order_id:
        raise HTTPException(409, "Razorpay order does not match the server order")
    signed = f"{result.order_id}|{payload.razorpay_payment_id}".encode()
    expected = hmac.new(settings.razorpay_key_secret.encode(), signed, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, payload.razorpay_signature):
        raise HTTPException(401, "Invalid Razorpay payment signature")
    return {"verified": True, "order_id": payload.razorpay_order_id, "payment_id": payload.razorpay_payment_id, "mode": "test"}


@app.post("/api/webhooks/razorpay")
async def razorpay_webhook(request: Request, x_razorpay_signature: str | None = Header(default=None)):
    body = await request.body()
    if not settings.razorpay_webhook_secret:
        raise HTTPException(409, "Razorpay webhook secret is not configured")
    expected = hmac.new(settings.razorpay_webhook_secret.encode(), body, hashlib.sha256).hexdigest()
    if not x_razorpay_signature or not hmac.compare_digest(expected, x_razorpay_signature):
        raise HTTPException(401, "Invalid webhook signature")
    try:
        event = json.loads(body)
    except json.JSONDecodeError as exc:
        raise HTTPException(400, "Invalid JSON") from exc
    return {"received": True, "event": event.get("event", "unknown")}
