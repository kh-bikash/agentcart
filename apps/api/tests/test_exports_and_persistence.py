import csv
import io
import json

from fastapi.testclient import TestClient
from pypdf import PdfReader

from app.main import app
from app.store import store


def create_session(client: TestClient) -> dict:
    client.post("/api/demo/reset")
    response = client.post(
        "/api/demo/start",
        json={"text": "wireless hot-swappable keyboard for programming under 6500"},
    )
    assert response.status_code == 200
    return response.json()


def test_pdf_export_is_branded_multipage_and_contains_financial_truth():
    with TestClient(app) as client:
        result = create_session(client)
        response = client.get(f"/api/audit/{result['session_id']}/export.pdf")
        assert response.status_code == 200
        assert response.headers["content-type"] == "application/pdf"
        assert response.content.startswith(b"%PDF")
        reader = PdfReader(io.BytesIO(response.content))
        assert len(reader.pages) >= 2
        text = "\n".join(page.extract_text() or "" for page in reader.pages)
        assert "AGENTCART / TRANSACTION AUDIT" in text
        assert "INR 6,098" in text
        assert "INR 599" in text
        assert "Payment Failed" in text
        assert "Recovery Policy Check" in text
        assert "SIMULATED PAYMENT OUTCOME" in text


def test_csv_export_is_excel_compatible_and_rfc4180_safe():
    with TestClient(app) as client:
        result = create_session(client)
        response = client.get(f"/api/audit/{result['session_id']}/export.csv")
        assert response.status_code == 200
        assert response.content.startswith(b"\xef\xbb\xbf")
        rows = list(csv.DictReader(io.StringIO(response.content.decode("utf-8-sig"))))
        assert len(rows) == 15
        assert rows[0]["sequence"] == "1"
        assert rows[-1]["event_type"] == "REVENUE_ATTRIBUTED"
        assert rows[-1]["amount_inr"] == "599"
        assert len(rows[-1]["integrity_hash"]) == 64
        json.loads(rows[-1]["metadata_json"])


def test_json_export_and_api_audit_share_integrity_hash():
    with TestClient(app) as client:
        result = create_session(client)
        audit = client.get(f"/api/audit/{result['session_id']}").json()
        exported = client.get(f"/api/audit/{result['session_id']}/export.json").json()
        assert exported["integrity_hash"] == audit["integrity_hash"]
        assert exported["payment_outcome_disclosure"] == "SIMULATED"


def test_session_survives_memory_cache_clear():
    with TestClient(app) as client:
        result = create_session(client)
        store.sessions.clear()
        response = client.get(f"/api/orders/{result['session_id']}")
        assert response.status_code == 200
        assert response.json()["value"] == 6098


def test_sse_replays_persisted_trace_in_order():
    with TestClient(app) as client:
        result = create_session(client)
        response = client.get(f"/api/sessions/{result['session_id']}/events?speed=0")
        assert response.status_code == 200
        body = response.text
        assert body.count("\ndata: ") == 16
        assert body.index("BUYER_REQUEST_RECEIVED") < body.index("PAYMENT_FAILED") < body.index("PAYMENT_SUCCESSFUL")
        assert "event: complete" in body


def test_sse_resume_id_beyond_trace_completes_without_crashing():
    with TestClient(app) as client:
        result = create_session(client)
        response = client.get(
            f"/api/sessions/{result['session_id']}/events?speed=0",
            headers={"Last-Event-ID": "999"},
        )
        assert response.status_code == 200
        assert "event: complete" in response.text


def test_unsigned_webhook_is_rejected_when_secret_is_unconfigured():
    with TestClient(app) as client:
        response = client.post("/api/webhooks/razorpay", json={"event": "payment.captured"})
        assert response.status_code == 409


def test_missing_session_exports_return_404():
    with TestClient(app) as client:
        for extension in ("pdf", "csv", "json"):
            assert client.get(f"/api/audit/missing/export.{extension}").status_code == 404
