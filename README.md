<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/agentcart-logo-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="docs/assets/agentcart-logo.svg" />
    <img src="docs/assets/agentcart-logo.svg" alt="AgentCart - policy-gated AI commerce" width="620" />
  </picture>
</p>

<p align="center">
  <strong>Make a Razorpay merchant buyable by autonomous agents - without giving an agent uncontrolled access to money.</strong>
</p>

<p align="center">
  <a href="https://agentcart-razorpay.vercel.app"><strong>Live product</strong></a>
  &nbsp;·&nbsp;
  <a href="https://agentcart-api.vercel.app/docs"><strong>Interactive API</strong></a>
  &nbsp;·&nbsp;
  <a href="ARCHITECTURE.md"><strong>Architecture notes</strong></a>
</p>

<p align="center">
  <a href="https://github.com/kh-bikash/agentcart/actions/workflows/ci.yml"><img src="https://github.com/kh-bikash/agentcart/actions/workflows/ci.yml/badge.svg" alt="CI status" /></a>
  <a href="https://github.com/kh-bikash/agentcart/releases/tag/v1.0.0"><img src="https://img.shields.io/badge/release-v1.0.0-14b8a6" alt="Release v1.0.0" /></a>
</p>

<p align="center">
  <img src="docs/assets/agentcart-hero.svg" alt="Animated AgentCart commerce workflow" width="100%" />
</p>

## The idea

AgentCart is a policy-gated AI commerce gateway for Razorpay merchants. It turns a natural-language buyer request into a typed intent, searches an agent-readable catalog, proposes a contextual cross-sell, validates independent buyer and merchant policies, executes through a registered payment boundary, handles one permitted failure, and persists every decision as exportable evidence.

The main transaction flow demonstrates the complete system:

| Buyer authorization | Base product | Contextual cross-sell | Final order | Agent revenue |
|---:|---:|---:|---:|---:|
| **INR 6,500 maximum** | KeyPro 75 · INR 5,499 | Wrist rest · INR 599 | **INR 6,098** | **+ INR 599** |

A scripted UPI authorization expires. AgentCart classifies the failure, reruns every buyer and merchant rule, allows exactly one already-authorized Card recovery, completes the order, and attributes only the demonstrated INR 599 increase.

> **Track 01 thesis:** agentic commerce needs a financial control plane, not an agent with a payment key.

## Why AgentCart

| Capability | Implementation |
|---|---|
| Grow merchant revenue | A relevant cross-sell raises the canonical order from INR 5,499 to INR 6,098 without crossing authorization. |
| Make the merchant agent-buyable | A versioned manifest, catalog, search, quote, policy, checkout, order, and audit surface is machine-readable. |
| Bound every money action | Buyer and merchant policies are deterministic services outside agent control. |
| Explain every decision | Fifteen ordered events preserve actor, status, reason, time, monetary context, policy evidence, and metadata. |
| Handle one failure gracefully | One recoverable UPI failure can switch only to an already-authorized Card route after full revalidation. |
| Integrate Razorpay correctly | The server creates a genuine test Order, verifies Checkout signatures against its persisted order, and validates webhook HMAC over the raw body. |

## Watch the system work

The repository includes the fully reproducible [cinematic product-demo source](videos/agentcart-demo/) built from real AgentCart screens, synchronized narration, click feedback, and camera-directed zooms.

1. Open the [live AgentCart workspace](https://agentcart-razorpay.vercel.app).
2. Select **Run AI Commerce Demo**.
3. Watch the intent, catalog, growth, policy, payment, recovery, confirmation, and attribution stages arrive live.
4. Open **View complete trail**.
5. Export the same durable record as a polished **PDF**, analysis-ready **CSV**, or canonical **JSON** file.

Razorpay credentials create a genuine test Order. The canonical UPI failure and Card recovery are deterministic, visibly labeled payment-outcome simulation until a browser Checkout result or webhook is supplied. AgentCart never represents simulated instrument authorization as a captured payment.

## Architecture

Agents propose typed decisions. Deterministic services own authorization, provider access, retries, persistence, and attribution.

```mermaid
flowchart LR
    Buyer["Buyer / Buyer Agent"] --> Intent["Intent Agent<br/>typed request"]
    Intent --> Catalog["Catalog Agent<br/>hard-filtered search"]
    Catalog --> Growth["Growth Agent<br/>contextual cross-sell"]
    Growth --> BuyerGate{"Buyer policy<br/>7 rules"}
    BuyerGate --> MerchantGate{"Merchant policy<br/>5 rules"}
    MerchantGate --> Tx["Transaction Agent"]
    Tx --> Provider["Registered PaymentProvider"]
    Provider --> Razorpay["Razorpay test Order"]
    Provider --> Result{"Payment result"}
    Result -->|recoverable| Recovery["Recovery Agent<br/>one retry maximum"]
    Recovery --> BuyerGate
    Result -->|success| Confirm["Order confirmation"]
    Confirm --> Measure["Measurement Agent<br/>exact attribution"]
    Measure --> Neon[("PostgreSQL / Neon")]
    Neon --> SSE["Resume-capable SSE"]
    Neon --> Evidence["PDF / CSV / JSON<br/>SHA-256 evidence"]
```

### Financial action lifecycle

```mermaid
flowchart LR
    P["PROPOSE"] --> V["VALIDATE"] --> A["AUTHORIZE"] --> E["EXECUTE"] --> X["VERIFY"] --> U["AUDIT"]
```

No agent can skip or reorder these gates. No agent receives a general-purpose URL, raw payment credential, or arbitrary HTTP tool.

### Canonical transaction sequence

```mermaid
sequenceDiagram
    autonumber
    actor B as Buyer Agent
    participant I as Intent + Catalog
    participant G as Growth Agent
    participant P as Policy Engine
    participant T as Transaction Agent
    participant R as Razorpay Boundary
    participant D as PostgreSQL

    B->>I: Keyboard request + INR 6,500 ceiling
    I->>I: Parse authorization and hard-filter 68 products
    I->>G: KeyPro 75 at INR 5,499
    G->>P: Propose wrist rest at INR 599
    P-->>T: Buyer + merchant policies approved
    T->>R: Create INR 6,098 test Order
    R-->>T: UPI authorization expired (scripted outcome)
    T->>P: Request one allowed Card recovery
    P-->>T: Full policy set re-approved
    T->>R: Card attempt 2 (scripted outcome)
    R-->>T: Success
    T->>D: Persist order, attempts, decisions, events, attribution
    D-->>B: SSE trace + PDF/CSV/JSON evidence
```

## Production topology

```mermaid
flowchart TB
    Browser["Browser"] -->|HTTPS| Web["Vercel · Next.js<br/>agentcart-razorpay.vercel.app"]
    Web -->|REST + SSE| API["Vercel · FastAPI<br/>agentcart-api.vercel.app"]
    API -->|TLS / pooled SQL| DB[("Neon PostgreSQL")]
    API -->|server-side SDK| RP["Razorpay Test Mode"]
    RP -->|raw-body signed webhook| API
    API --> Export["Server-generated evidence<br/>PDF · CSV · JSON"]
```

The web and API are separate Vercel projects so the browser bundle and Python runtime can scale independently. Neon is the durability boundary. CORS is restricted to known product origins, and all secrets remain in the API environment.

## System components

| Component | Responsibility | Important boundary |
|---|---|---|
| Next.js workspace | Merchant dashboard, animated transaction playback, policy center, audit timeline, exports | Receives only public API origin; never receives provider secrets |
| Buyer Intent Agent | Converts free text into a typed request and bounded authorization | Extracted spend limit can be preserved or reduced, never silently raised |
| Catalog Agent | Applies hard requirements before ranking eligible products | Ranking cannot resurrect inventory, category, or budget failures |
| Merchant Growth Agent | Proposes a complementary item and its incremental value | A proposal is not authorization; every addition passes both policy gates |
| Policy Engine | Evaluates buyer and merchant rules as deterministic checks | Produces an explicit PASS/FAIL record for each rule |
| Transaction Agent | Creates the provider order and advances the allowed state machine | Talks only through the registered `PaymentProvider` interface |
| Recovery Agent | Classifies a recoverable failure and requests one alternate route | Retry count is structurally capped at one; all policies run again |
| Measurement Agent | Writes exact incremental revenue | Uses `final_order_value - base_order_value`, not estimated lift |
| FastAPI service | Public contract, orchestration, signature verification, SSE, exports | Validates payloads with Pydantic and fails closed at payment boundaries |
| PostgreSQL repository | Durable sessions, products, policies, decisions, attempts, events, attribution | In-memory cache is an optimization, never the source of truth |

## Policy control plane

The canonical checkout evaluates twelve explicit controls across two independent policy owners.

### Buyer-owned rules

| Rule | What it prevents |
|---|---|
| `MAX_SPEND` | Spending above the buyer's authorized ceiling |
| `APPROVAL_THRESHOLD` | Autonomous execution when human approval is required |
| `CROSS_SELL_PERMISSION` | Adding an item when cross-sells are disabled |
| `CROSS_SELL_LIMIT` | Excessive additional value even when the total fits |
| `CATEGORY_ALLOWED` | Buying outside approved product categories |
| `MERCHANT_TRUST` | Transacting with an unapproved merchant |
| `PAYMENT_METHOD` | Switching to an instrument the buyer never authorized |

### Merchant-owned rules

| Rule | What it prevents |
|---|---|
| `INVENTORY_AVAILABLE` | Selling below the merchant's inventory floor |
| `AUTO_UPSELL` | Agent-driven additions when merchant automation is disabled |
| `UPSELL_PERCENTAGE` | Over-aggressive growth relative to the base order |
| `MAXIMUM_ORDER` | Autonomous orders above the merchant's limit |
| `PRODUCT_ELIGIBILITY` | Selling a category excluded from autonomous commerce |

The recovery path reruns both sets. A previous approval is never treated as permanent after the payment route changes.

## Razorpay integration and trust boundaries

AgentCart follows the server-owned Order and signature model:

1. FastAPI creates the Razorpay test Order in currency subunits.
2. The returned provider Order ID is stored against the AgentCart session.
3. Browser Checkout can use that Order ID without receiving the Key Secret.
4. On success, `/api/payments/razorpay/verify` loads the expected order from PostgreSQL.
5. It rejects an order mismatch before validating `HMAC-SHA256(order_id|payment_id)`.
6. `/api/webhooks/razorpay` verifies `X-Razorpay-Signature` against the untouched request body before JSON parsing.
7. A missing webhook secret fails closed; an invalid signature returns `401`.

Recommended webhook events for this project are `payment.captured`, `payment.failed`, and `order.paid`.

Official references: [Checkout integration](https://razorpay.com/docs/payments/payment-gateway/web-integration/standard/integration-steps/), [Orders API](https://razorpay.com/docs/api/orders/create/), and [webhook validation](https://razorpay.com/docs/webhooks/validate-test/).

## Durable data model

```mermaid
erDiagram
    MERCHANT ||--o{ PRODUCT : owns
    PRODUCT ||--|| INVENTORY : tracks
    MERCHANT ||--o{ POLICY : configures
    MERCHANT ||--o{ BUYER_SESSION : serves
    BUYER_SESSION ||--|| BUYER_AUTHORIZATION : binds
    BUYER_SESSION ||--o{ QUOTE : produces
    BUYER_SESSION ||--|| CART : builds
    CART ||--o{ CART_ITEM : contains
    PRODUCT ||--o{ CART_ITEM : references
    BUYER_SESSION ||--o{ COMMERCE_ORDER : creates
    COMMERCE_ORDER ||--o{ PAYMENT : attempts
    BUYER_SESSION ||--o{ AGENT_RUN : records
    BUYER_SESSION ||--o{ AGENT_DECISION : explains
    BUYER_SESSION ||--o{ AUDIT_EVENT : emits
    COMMERCE_ORDER ||--|| REVENUE_ATTRIBUTION : measures
```

PostgreSQL stores merchant policy, the 68-product catalog and inventory, session snapshots, authorization, quotes, cart items, provider orders, both payment attempts, agent runs, decisions, audit events, and exact revenue attribution. A cache miss reconstructs the complete result from the persisted snapshot.

## Live audit and evidence exports

`GET /api/sessions/{session_id}/events` replays persisted events as Server-Sent Events. Ordered IDs and `Last-Event-ID` support safe reconnection. The stream ends with an explicit `complete` event.

All exports are produced server-side from the same persisted session and share one canonical SHA-256 integrity hash.

| Format | Designed for | Contract |
|---|---|---|
| PDF | Merchants, operations, compliance review | Branded A4 report, summary, policy evidence, complete timeline, disclosure, hash, page numbers |
| CSV | Excel, Sheets, BI, investigations | UTF-8 BOM, RFC 4180-compatible rows, stable 17-column schema, nested metadata preserved as JSON |
| JSON | Machines, replay, integrations | Complete nested record with normalized events and integrity metadata |

CSV schema:

```text
session_id,order_id,sequence,timestamp_utc,elapsed_seconds,actor,
event_type,status,summary,provider,payment_method,amount_inr,
policy_rules,policy_result,retry_number,metadata_json,integrity_hash
```

Committed examples: [audit PDF](output/pdf/agentcart-audit-sample.pdf) and [audit CSV](output/csv/agentcart-audit-sample.csv).

## API contract

| Method | Route | Purpose |
|---|---|---|
| `GET` | `/` | Human-friendly service index for deployment previews |
| `GET` | `/health` | Runtime, database, and provider readiness |
| `GET` | `/.well-known/agent-commerce` | Versioned agent-commerce manifest |
| `GET` | `/api/catalog` | Structured catalog with attributes and inventory |
| `GET` | `/api/catalog/{product_id}` | Product lookup |
| `POST` | `/api/buyer/intent` | Parse bounded natural-language intent |
| `POST` | `/api/agent/search` | Hard-filtered product ranking |
| `POST` | `/api/quotes` | Generate a time-bounded quote |
| `POST` | `/api/policies/check` | Evaluate buyer and merchant controls |
| `GET/PUT` | `/api/policies` | Read or update merchant autonomy policy |
| `POST` | `/api/checkout` | Execute the exact typed cart after catalog and policy revalidation |
| `POST` | `/api/demo/start` | Start the canonical commerce workflow |
| `GET` | `/api/orders/{session_id}` | Retrieve a durable result |
| `GET` | `/api/sessions/{session_id}/events` | Resume-capable SSE event replay |
| `GET` | `/api/audit/{session_id}` | Audit record and integrity hash |
| `GET` | `/api/audit/{session_id}/export.pdf` | Human-readable evidence report |
| `GET` | `/api/audit/{session_id}/export.csv` | Analysis-ready evidence table |
| `GET` | `/api/audit/{session_id}/export.json` | Canonical evidence record |
| `GET` | `/api/revenue` | Persisted attribution summary |
| `GET` | `/api/integrations/razorpay` | Provider configuration state, never secrets |
| `POST` | `/api/payments/razorpay/verify` | Server-order-bound Checkout HMAC verification |
| `POST` | `/api/webhooks/razorpay` | Raw-body webhook HMAC verification |

OpenAPI is live at [agentcart-api.vercel.app/docs](https://agentcart-api.vercel.app/docs).

## Technology and tool usage

| Technology | Where it is used | Why it fits |
|---|---|---|
| Next.js 15 + React 19 | Merchant experience | Production rendering, typed UI composition, and straightforward Vercel delivery |
| TypeScript | Frontend contract | Compile-time safety for audit, policy, product, and payment states |
| Framer Motion | Transaction narrative | Makes the agent lifecycle legible without hiding state transitions |
| FastAPI | Commerce API | Typed contracts, OpenAPI, async SSE, and compact Python payment integration |
| Pydantic | Request/response boundary | Rejects malformed commerce inputs before orchestration |
| SQLAlchemy 2 | Persistence layer | Explicit relational model and PostgreSQL/SQLite test compatibility |
| Neon PostgreSQL | Production durability | Managed TLS PostgreSQL with pooled serverless connections |
| Razorpay Python SDK | Payment provider adapter | Genuine server-side test Order creation |
| HMAC-SHA256 | Checkout and webhook verification | Constant-time signature verification over server-owned inputs/raw bodies |
| ReportLab | Audit PDF exports | Deterministic, server-side, paginated PDF generation |
| Python CSV module | Audit CSV | Standards-compatible quoting and deterministic column order |
| Server-Sent Events | Live audit trace | Simple ordered replay with native reconnection semantics |
| Docker Compose | Local full stack | One command starts PostgreSQL, API, and web with health dependencies |
| Vercel | Public product and API | Independent Next.js and Python deployments with sensitive environment variables |
| pytest + Next build | Verification | Financial invariants, persistence, exports, webhook failure modes, and production compilation |

## Run locally

### Full stack with Docker

```bash
copy .env.example .env
docker compose up --build
```

| Service | URL |
|---|---|
| Product | http://localhost:3000 |
| OpenAPI | http://localhost:8000/docs |
| Health | http://localhost:8000/health |

PostgreSQL data survives container restarts in the `agentcart_postgres` volume. The API waits for PostgreSQL health; the web waits for API health.

### Configuration

| Variable | Scope | Purpose |
|---|---|---|
| `ENVIRONMENT` | API | Runtime mode; production hides destructive demo-maintenance routes |
| `DATABASE_URL` | API | SQLAlchemy PostgreSQL connection; use the `postgresql+psycopg://` scheme |
| `CORS_ORIGINS` | API | Comma-separated trusted web origins |
| `RAZORPAY_KEY_ID` | API secret | Razorpay test Key ID |
| `RAZORPAY_KEY_SECRET` | API secret | Creates Orders and verifies Checkout signatures |
| `RAZORPAY_WEBHOOK_SECRET` | API secret | Verifies `X-Razorpay-Signature`; separate from the API secret |
| `NEXT_PUBLIC_API_URL` | Web public | Browser-visible AgentCart API origin |

Never commit `.env`. Use Razorpay **test-mode** keys during development. Rotate any credential shared through screenshots, chat, logs, or recordings.

## Verification

```bash
cd apps/api
pytest -q

cd ../web
pnpm install --frozen-lockfile
pnpm build
```

The backend suite covers:

- spend, category, inventory, cross-sell, and merchant autonomy boundaries;
- exact typed-cart execution, hard-constraint rejection, and contextual cross-sell enforcement;
- database-backed health readiness and production reset-route protection;
- full policy revalidation before recovery;
- exactly one retry and exact INR 599 attribution;
- PostgreSQL-compatible foreign-key ordering and cache-loss persistence;
- ordered/resumable SSE delivery;
- PDF, CSV, and JSON export contracts;
- fail-closed Razorpay webhook behavior.

Generate fresh committed export examples with:

```bash
python scripts/generate_sample_exports.py
```

## Repository map

```text
Agentcart/
├── apps/
│   ├── web/                  # Next.js merchant workspace
│   └── api/
│       ├── app/              # FastAPI, policies, providers, DB, SSE, exports
│       └── tests/            # Financial and evidence invariants
├── docs/assets/              # Custom AgentCart README identity and animation
├── output/
│   ├── csv/                  # Example audit CSV
│   └── pdf/                  # Example audit PDF
├── scripts/                  # Reproducible artifact generators
├── videos/agentcart-demo/    # Cinematic demo source, narration, and real UI assets
├── ARCHITECTURE.md           # Trust boundaries and design details
└── docker-compose.yml        # Local PostgreSQL + API + web stack
```

## Design choices and honest limitations

- AgentCart exposes an internal `agentcart-internal-v1` surface. ACP, AP2, and x402 are explicit adapter seams, not unsupported compatibility claims.
- The canonical payment failure/recovery is deterministic and labeled simulated. A real Razorpay test Order is still created when credentials exist.
- Revenue figures outside the canonical demo workspace are illustrative dashboard data; persisted per-order attribution is exact.
- The destructive demo reset route is available for local/test maintenance and hidden automatically on Vercel production deployments.
- Schema creation is automatic for this project. A production rollout should add versioned migrations, authentication/tenant isolation, idempotent webhook storage, and background reconciliation.
- An autonomous agent cannot access arbitrary network destinations or payment secrets.

## Project documentation

- [Architecture notes](ARCHITECTURE.md) - concise trust and data boundaries.

---

<p align="center">
  <strong>AgentCart</strong><br/>
  AI commerce with permission, proof, and a graceful recovery path.
</p>
