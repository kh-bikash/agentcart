# AgentCart architecture

AgentCart is a policy-gated commerce gateway. Agents produce typed proposals; deterministic code owns authorization, provider access, recovery limits, persistence, and attribution.

```mermaid
flowchart TD
    B["Buyer / Buyer Agent"] --> I["Buyer Intent Agent"]
    I --> C["Machine-Readable Catalog"]
    C --> CA["Catalog Agent"]
    CA --> GA["Merchant Growth Agent"]
    GA --> BP["Buyer Policy Gate"]
    BP --> MP["Merchant Policy Gate"]
    MP --> TA["Transaction Agent"]
    TA --> PP["PaymentProvider Boundary"]
    PP --> RZ["Razorpay Test Orders"]
    PP --> DP["Explicit Demo Provider"]
    PP --> PR{"Payment result"}
    PR -->|Recoverable failure| RA["Recovery Agent"]
    RA --> BP
    PR -->|Success| O["Order Confirmation"]
    O --> M["Measurement Agent"]
    M --> DB[("PostgreSQL")]
    DB --> SSE["Resume-capable SSE"]
    DB --> EX["PDF / CSV / JSON"]
```

## Trust model

The execution lifecycle is `PROPOSE → VALIDATE → AUTHORIZE → EXECUTE → VERIFY → AUDIT`.

- Buyer intent cannot raise its own authorization ceiling.
- Catalog ranking happens only after hard constraints pass.
- Typed checkout cannot substitute the canonical demo cart: the requested base product and optional cross-sell are executed exactly or rejected.
- The growth agent can propose, but cannot add an item outside policy.
- Buyer and merchant policy checks are deterministic and independently recorded.
- Payment credentials are available only inside the registered provider boundary.
- No agent receives an arbitrary URL or a general-purpose network tool.
- Revenue attribution is `final_order_value - base_order_value`, not estimated lift.

## Persistence model

PostgreSQL is the source of truth. The repository stores merchant policy, catalog and inventory, buyer session snapshots, authorization, carts and items, orders, both payment attempts, agent runs and decisions, audit events, and revenue attribution. An in-process cache improves repeated reads but is never the durability boundary; a cache miss reconstructs the complete result from the persisted snapshot.

Schema creation and deterministic demo seeding happen during API startup. Explicit flush ordering preserves foreign-key correctness in PostgreSQL and in SQLite-backed tests with foreign keys enabled. The health endpoint executes a database probe so deployment readiness proves the durability boundary is reachable, not merely that the API process started.

## Live trace and evidence

`GET /api/sessions/{session_id}/events` replays persisted events as Server-Sent Events. Ordered event IDs and `Last-Event-ID` allow safe reconnection; the stream ends with an explicit `complete` event. The UI falls back to a deterministic local replay only when the API is unavailable.

PDF, CSV, and JSON exports are generated server-side from the same persisted session. A canonical SHA-256 hash covers the normalized record. The PDF is paginated and human-readable; CSV is UTF-8 BOM/RFC 4180 for Excel and analysis; JSON preserves the complete nested metadata.

## Payment providers

`PaymentProvider` has two implementations:

- `RazorpayPaymentProvider` creates genuine test-mode Orders using server-side credentials and currency subunits.
- `DemoPaymentProvider` creates deterministic, visibly simulated outcomes for the canonical recovery story.

Razorpay Checkout success is not trusted directly. `/api/payments/razorpay/verify` loads the expected order from the persisted session, checks the client order matches it, and compares an HMAC-SHA256 signature using the server secret. The webhook endpoint fails closed when no webhook secret exists and verifies the signature over the raw body before JSON parsing.

## Recovery invariant

The canonical scenario permits exactly one automatic retry. UPI may change to Card only because Card is already authorized by the buyer. The full buyer and merchant policy set is rerun before the retry. A second recovery attempt is structurally unavailable.

## Protocol surface

`InternalAgentCommerceAdapter` exposes AgentCart's own versioned manifest and structured catalog. ACP, AP2, and x402 remain future adapter seams. Compatibility is not claimed until an adapter and conformance suite exist.

## Demo safety

The reset endpoint exists only for deterministic local and test maintenance. It is hidden when `ENVIRONMENT=production` or Vercel supplies `VERCEL_ENV=production`, preventing public deletion of persisted submission evidence.
