# AgentCart

**The policy-gated AI commerce gateway for Razorpay merchants**

AgentCart makes a merchant catalog directly transactable by autonomous AI buyers. It converts a natural-language purchase request into bounded authorization, selects a product, proposes a relevant cross-sell, validates buyer and merchant policies, executes through a registered payment provider, recovers once from a permitted failure, and records every decision in an exportable audit trail.

The canonical demo grows a ₹5,499 keyboard order by ₹599 without exceeding the buyer's ₹6,500 ceiling. A deliberately failed UPI attempt is classified, every policy is rerun, one Card recovery is allowed, and exactly ₹599 is attributed as agent revenue.

## Why this fits Razorpay Track 01

- **Agent-readable commerce:** versioned storefront manifest and structured catalog/search/quote APIs.
- **Revenue growth:** contextual cross-sell constrained by buyer authorization and merchant policy.
- **End-to-end transaction:** typed intent through order, recovery, confirmation, and attribution.
- **Explainable money movement:** deterministic policy gates and durable chronological events.
- **Graceful failure:** one bounded recovery path, never an unbounded retry loop.
- **Razorpay-ready boundary:** server-created test orders, server-side payment signature verification, and raw-body webhook HMAC validation.

## Judge demo — 60 seconds

1. Open `http://localhost:3000` and click **Run AI Commerce Demo**.
2. Watch the buyer request become a bounded ₹6,500 authorization.
3. See KeyPro 75 selected at ₹5,499 and a relevant ₹599 wrist rest proposed.
4. Inspect the independent buyer and merchant policy approvals.
5. Watch UPI fail with `AUTHORIZATION_EXPIRED`, then see one policy-revalidated Card recovery.
6. Confirm the ₹6,098 order and ₹599 incremental revenue.
7. Open **View complete trail** and export the evidence as polished PDF, RFC 4180 CSV, or integrity-protected JSON.

The 45-second playback is intentionally paced for presentation. Without Razorpay keys, every payment outcome is labeled **Demo provider · Simulated**. With test keys, the API creates a genuine Razorpay test order; browser Checkout/webhook confirmation remains a distinct trust boundary.

## Run everything

```bash
copy .env.example .env
docker compose up --build
```

- Product: `http://localhost:3000`
- OpenAPI: `http://localhost:8000/docs`
- Health: `http://localhost:8000/health`

Both application containers have health checks and wait for PostgreSQL/API readiness. PostgreSQL data survives container restarts in the `agentcart_postgres` volume.

## Architecture

```mermaid
flowchart LR
    Buyer["Buyer / Buyer Agent"] --> Intent["Typed Intent"]
    Intent --> Catalog["Structured Catalog"]
    Catalog --> Growth["Growth Proposal"]
    Growth --> Policy["Buyer + Merchant Policy Gates"]
    Policy --> Tx["Transaction Agent"]
    Tx --> Provider["Razorpay Test or Explicit Demo Provider"]
    Provider --> Recovery["One Bounded Recovery"]
    Recovery --> Store["PostgreSQL Audit + Attribution"]
    Store --> SSE["SSE Live Trace"]
    Store --> Export["PDF / CSV / JSON Evidence"]
```

Agents propose typed decisions; deterministic services own financial authorization and execution. See [ARCHITECTURE.md](ARCHITECTURE.md) for trust boundaries and persistence details.

## API surface

| Method | Route | Purpose |
|---|---|---|
| `GET` | `/.well-known/agent-commerce` | Versioned agent-commerce manifest |
| `GET` | `/api/catalog` | Machine-readable catalog |
| `POST` | `/api/buyer/intent` | Parse bounded purchase intent |
| `POST` | `/api/agent/search` | Hard-filtered product ranking |
| `POST` | `/api/quotes` | Policy-aware quote |
| `POST` | `/api/policies/check` | Deterministic buyer and merchant validation |
| `POST` | `/api/checkout` | Run the typed commerce workflow |
| `GET` | `/api/sessions/{id}/events` | Resume-capable SSE audit replay |
| `GET` | `/api/audit/{id}` | Audit record plus integrity hash |
| `GET` | `/api/audit/{id}/export.pdf` | Branded, paginated human-readable report |
| `GET` | `/api/audit/{id}/export.csv` | UTF-8 BOM, Excel-compatible RFC 4180 data |
| `GET` | `/api/audit/{id}/export.json` | Canonical machine-readable evidence |
| `POST` | `/api/payments/razorpay/verify` | Server-order-bound Checkout HMAC verification |
| `POST` | `/api/webhooks/razorpay` | Raw-body webhook HMAC verification |

ACP, AP2, and x402 remain explicit future adapter seams; the project does not claim unsupported protocol compliance.

## Audit export contract

Every format contains the same ordered 15-event trace and SHA-256 integrity hash. CSV fields are stable and analysis-ready:

```text
session_id, order_id, sequence, timestamp_utc, elapsed_seconds,
actor, event_type, status, summary, provider, payment_method,
amount_inr, policy_rules, policy_result, retry_number,
metadata_json, integrity_hash
```

Submission-ready examples are committed under `output/pdf` and `output/csv`. Generate fresh examples with:

```bash
python scripts/generate_sample_exports.py
```

## Razorpay boundary

AgentCart follows Razorpay's documented flow: create an Order server-side using currency subunits, bind Checkout to that order, verify `order_id|payment_id` with the server secret, and validate webhook signatures against the unmodified request body. The verifier resolves the expected order from AgentCart's persisted session rather than trusting a client-supplied order alone.

Official references: [Standard Checkout integration](https://razorpay.com/docs/payments/payment-gateway/web-integration/standard/integration-steps/), [Orders API](https://razorpay.com/docs/api/orders/create/), and [webhook validation](https://razorpay.com/docs/webhooks/validate-test/).

## Configuration

Copy `.env.example`. Test secrets stay server-side and are never exposed in the UI.

| Variable | Purpose |
|---|---|
| `RAZORPAY_KEY_ID` | Razorpay test Key ID |
| `RAZORPAY_KEY_SECRET` | Creates orders and verifies Checkout signatures |
| `RAZORPAY_WEBHOOK_SECRET` | Verifies `X-Razorpay-Signature` |
| `NEXT_PUBLIC_API_URL` | Browser-visible AgentCart API origin |
| `DATABASE_URL` | SQLAlchemy PostgreSQL connection |

## Verification

```bash
cd apps/api
pytest -q

cd ../web
npm run build
```

The automated suite covers financial boundaries, inventory, cross-sell limits, one-retry recovery, policy revalidation, exact attribution, PostgreSQL-compatible foreign-key ordering, persistence after cache loss, ordered/resumable SSE, all export formats, and fail-closed Razorpay webhook behavior.

## Reset

```bash
curl -X POST http://localhost:8000/api/demo/reset
```

AgentCart deliberately avoids fake protocol badges, arbitrary model-controlled HTTP, hidden payment simulation, and speculative revenue claims. It focuses on the Track 01 bar: a sellable merchant, explainable money decisions, bounded execution, and one failure handled gracefully.
