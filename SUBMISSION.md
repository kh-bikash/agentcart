# AgentCart submission brief

## One-line pitch

AgentCart is a policy-gated AI commerce gateway that makes Razorpay merchants transactable by autonomous buyers while safely growing revenue and exporting every money decision as verifiable evidence.

## The moment judges should remember

A buyer authorizes at most ₹6,500. AgentCart selects a ₹5,499 keyboard, adds a useful ₹599 cross-sell, recovers from one expired UPI authorization only after every policy passes again, completes at ₹6,098, and attributes exactly ₹599 — with the entire decision chain persisted and exportable.

## Recommended presentation order

1. State the gap: merchant pages are human-readable, not safely agent-transactable.
2. Run the live demo and narrate the authorization ceiling.
3. Pause on the cross-sell and show that total spend remains bounded.
4. Let the payment fail; emphasize one retry and complete policy revalidation.
5. Show the completed order and exact incremental attribution.
6. Open the full audit trail and export the PDF/CSV evidence.
7. Close on the Razorpay boundary: real test Orders when credentials exist, server-side signature verification, and fail-closed webhooks.

## Claims we can defend

- 68-item structured demo catalog with inventory.
- Independent buyer and merchant policy gates.
- Exactly one authorized recovery attempt.
- PostgreSQL durability across API restarts.
- Resume-capable SSE event delivery.
- 15 ordered audit events in PDF, CSV, and JSON.
- SHA-256 export integrity hash.
- Razorpay server-order-bound Checkout signature verification.
- Explicit separation between real test Orders and simulated instrument outcomes.

## Setup checklist

- `docker compose up --build`
- Confirm Web and API containers are healthy.
- Run the demo once before presenting to warm the containers.
- Keep the audit screen open in a second tab as a fallback.
- If using Razorpay test mode, add all three test secrets to `.env` and validate a test Checkout before the judging session.
