from datetime import UTC, datetime, timedelta
import re
from uuid import uuid4

from .catalog import CATALOG, get_product, search_catalog
from .config import Settings
from .payments import DemoPaymentProvider, PaymentProvider, RazorpayPaymentProvider
from .policies import validate_buyer_policy, validate_merchant_policy
from .schemas import (
    AuditEvent,
    Authorization,
    Budget,
    DemoResult,
    GrowthDecision,
    MerchantPolicy,
    PaymentMethod,
    RankedProduct,
    StructuredIntent,
)


DEMO_REQUEST = "I need a wireless mechanical keyboard for programming. My total budget is ₹6,500. Prefer hot-swappable switches. Don't spend above ₹6,500 without asking me."


def parse_intent(text: str) -> StructuredIntent:
    lower = text.lower()
    # Deterministic safety baseline. An LLM provider can propose this same schema, but
    # authorization values are extracted/bounded in code and never expanded by a model.
    maximum = 6500
    numeric_tokens = re.findall(r"\d[\d,]*", text)
    if numeric_tokens:
        candidates = [int(value.replace(",", "")) for value in numeric_tokens if int(value.replace(",", "")) >= 500]
        if candidates:
            maximum = min(candidates)
    category_aliases = (
        ("keyboard", "mechanical_keyboard"),
        ("mouse", "mouse"),
        ("headphone", "headphones"),
        ("monitor", "monitor"),
        ("laptop stand", "laptop_accessory"),
        ("webcam", "webcam"),
        ("usb hub", "usb_hub"),
        ("desk accessory", "desk_accessory"),
    )
    category = next((value for keyword, value in category_aliases if keyword in lower), "unknown")
    requirements: dict[str, object] = {}
    if "wireless" in lower:
        requirements["wireless"] = True
    if any(keyword in lower for keyword in ("hot-swappable", "hot swappable", "hot-swap")):
        requirements["hot_swappable"] = True
    if "program" in lower:
        requirements["use_case"] = "programming"
    elif "office" in lower:
        requirements["use_case"] = "office"
    allowed_categories = [category]
    if category != "desk_accessory":
        allowed_categories.append("desk_accessory")
    return StructuredIntent(
        category=category,
        requirements=requirements,
        preferences={"layout": "75%"} if "75" in lower else {},
        budget=Budget(maximum=maximum),
        authorization=Authorization(
            max_transaction=maximum,
            approval_threshold=maximum,
            allowed_categories=allowed_categories,
        ),
    )


def recommend_cross_sell(selection: RankedProduct, intent: StructuredIntent) -> GrowthDecision:
    wrist_rest = get_product("prod_wristrest_01")
    assert wrist_rest is not None
    total = selection.product.price + wrist_rest.price
    allowed = (
        intent.authorization.allow_cross_sell
        and wrist_rest.price <= intent.authorization.max_cross_sell_value
        and total <= intent.authorization.max_transaction
        and selection.product.category in wrist_rest.attributes.get("complements", [])
    )
    return GrowthDecision(
        recommended_product=wrist_rest if allowed else None,
        incremental_revenue=wrist_rest.price if allowed else 0,
        expected_attach_probability=0.72 if allowed else 0,
        buyer_budget_after_addition=total if allowed else selection.product.price,
        within_authorization=allowed,
        decision_summary=(
            "The wrist rest is directly complementary to the selected 75% keyboard and keeps the total within the buyer's authorization."
            if allowed else "No relevant cross-sell fits the buyer and merchant policy boundaries."
        ),
    )


class DemoOrchestrator:
    def __init__(
        self,
        settings: Settings,
        provider: PaymentProvider | None = None,
        merchant_policy: MerchantPolicy | None = None,
    ):
        self.settings = settings
        self.provider = provider or self._provider()
        self.merchant_policy = merchant_policy or MerchantPolicy()
        self.events: list[AuditEvent] = []
        self.session_id = ""
        self.started_at = datetime.now(UTC)

    def _provider(self) -> PaymentProvider:
        if self.settings.razorpay_configured:
            return RazorpayPaymentProvider(self.settings.razorpay_key_id or "", self.settings.razorpay_key_secret or "")
        return DemoPaymentProvider()

    def audit(self, offset: int, actor: str, event_type: str, status: str, summary: str, **metadata: object) -> None:
        self.events.append(
            AuditEvent(
                id=f"evt_{uuid4().hex[:12]}",
                session_id=self.session_id,
                actor=actor,
                event_type=event_type,
                status=status,
                summary=summary,
                metadata=metadata,
                created_at=self.started_at + timedelta(seconds=offset),
                offset_seconds=offset,
            )
        )

    def run(self, text: str = DEMO_REQUEST) -> DemoResult:
        intent = parse_intent(text)
        ranked = search_catalog(intent)
        if not ranked:
            raise ValueError("No catalog product satisfies the hard constraints")
        selection = ranked[0]
        growth = recommend_cross_sell(selection, intent)
        return self._execute(intent, selection, growth, text, len(ranked))

    def run_checkout(
        self,
        intent: StructuredIntent,
        product_id: str,
        cross_sell_id: str | None = None,
    ) -> DemoResult:
        """Execute the exact typed cart after independently rechecking catalog eligibility."""
        ranked = search_catalog(intent)
        selection = next((item for item in ranked if item.product.id == product_id), None)
        if not get_product(product_id):
            raise LookupError("Product not found")
        if not selection:
            raise PermissionError("Selected product does not satisfy the buyer's hard constraints")

        if cross_sell_id is None:
            growth = GrowthDecision(
                recommended_product=None,
                incremental_revenue=0,
                expected_attach_probability=0,
                buyer_budget_after_addition=selection.product.price,
                within_authorization=True,
                decision_summary="No cross-sell was requested; the base order continues through both policy gates.",
            )
        else:
            cross_sell = get_product(cross_sell_id)
            if not cross_sell:
                raise LookupError("Cross-sell product not found")
            if cross_sell.id == selection.product.id:
                raise ValueError("Cross-sell must be different from the base product")
            complements = cross_sell.attributes.get("complements", [])
            if selection.product.category not in complements:
                raise PermissionError("Cross-sell is not contextually relevant to the selected product")
            total = selection.product.price + cross_sell.price
            within_authorization = (
                intent.authorization.allow_cross_sell
                and cross_sell.price <= intent.authorization.max_cross_sell_value
                and total <= intent.authorization.max_transaction
            )
            growth = GrowthDecision(
                recommended_product=cross_sell,
                incremental_revenue=cross_sell.price,
                expected_attach_probability=0.72,
                buyer_budget_after_addition=total,
                within_authorization=within_authorization,
                decision_summary=(
                    f"{cross_sell.name} complements {selection.product.name}; the proposal still requires buyer and merchant policy approval."
                ),
            )
        raw_request = f"Typed checkout for {product_id}" + (f" with {cross_sell_id}" if cross_sell_id else "")
        return self._execute(intent, selection, growth, raw_request, len(ranked))

    def _execute(
        self,
        intent: StructuredIntent,
        selection: RankedProduct,
        growth: GrowthDecision,
        raw_request: str,
        eligible_count: int,
    ) -> DemoResult:
        self.session_id = f"session_{uuid4().hex[:12]}"
        self.events = []
        self.started_at = datetime.now(UTC)
        self.audit(
            0,
            "Buyer Agent",
            "BUYER_REQUEST_RECEIVED",
            "RECEIVED",
            f"{intent.category.replace('_', ' ').title()} requested with a hard ₹{intent.authorization.max_transaction:,} ceiling.",
            request=raw_request,
        )
        self.audit(3, "Buyer Intent Agent", "INTENT_PARSED", "SUCCESS", "Converted natural language into bounded, structured purchase authorization.", max_spend=intent.authorization.max_transaction)
        self.audit(6, "Catalog Agent", "CATALOG_SEARCH", "SUCCESS", f"{len(CATALOG)} products evaluated; {eligible_count} passed hard constraints.", evaluated=len(CATALOG), eligible=eligible_count)
        self.audit(
            9,
            "Catalog Agent",
            "PRODUCT_SELECTED",
            "SUCCESS",
            f"{selection.product.name} satisfied the hard requirements and was selected within budget.",
            product_id=selection.product.id,
            amount=selection.product.price,
            match_score=selection.match_score,
        )
        growth_status = "PROPOSED" if growth.recommended_product else "SKIPPED"
        self.audit(
            12,
            "Merchant Growth Agent",
            "GROWTH_OPPORTUNITY",
            growth_status,
            growth.decision_summary,
            product_id=growth.recommended_product.id if growth.recommended_product else None,
            amount=growth.incremental_revenue,
            attach_probability=growth.expected_attach_probability,
        )
        products = [selection.product] + ([growth.recommended_product] if growth.recommended_product else [])
        total = sum(product.price for product in products)

        buyer_policy = validate_buyer_policy(intent.authorization, products, total, PaymentMethod.UPI)
        self.audit(15, "Policy Engine", "BUYER_POLICY_CHECK", "APPROVED" if buyer_policy.approved else "BLOCKED", "Buyer spend, category, merchant, cross-sell, and payment permissions validated.", checks=[check.model_dump() for check in buyer_policy.checks])
        merchant_policy = validate_merchant_policy(self.merchant_policy, products, total)
        self.audit(18, "Policy Engine", "MERCHANT_POLICY_CHECK", "APPROVED" if merchant_policy.approved else "BLOCKED", "Inventory, product eligibility, order value, and upsell limit validated.", checks=[check.model_dump() for check in merchant_policy.checks])
        if not buyer_policy.approved or not merchant_policy.approved:
            raise PermissionError("Transaction blocked by policy")

        order_id = self.provider.create_order(total, "INR", self.session_id)
        self.audit(21, "Transaction Agent", "PAYMENT_ORDER_CREATED", "SUCCESS", f"{self.provider.name} order created for ₹{total:,}.", provider_order_id=order_id, provider=self.provider.name, simulated=self.provider.simulated)

        payment = self.provider.pay(order_id, total, PaymentMethod.UPI, attempt=1)
        # In live Razorpay mode Checkout finishes this asynchronously. The deterministic
        # demo still uses an explicitly marked simulated failure/recovery story.
        if payment.status == "PENDING_CHECKOUT":
            payment = DemoPaymentProvider().pay(order_id, total, PaymentMethod.UPI, attempt=1)
        self.audit(25, "Transaction Agent", "PAYMENT_FAILED", "FAILED", "UPI authorization expired. The failure is recoverable.", payment_id=payment.id, reason="AUTHORIZATION_EXPIRED", method="UPI")

        if not self.merchant_policy.allow_alternative_payment_recovery:
            raise PermissionError("Merchant policy blocks automatic recovery")
        self.audit(28, "Recovery Agent", "RECOVERY_STARTED", "RUNNING", "Classified AUTHORIZATION_EXPIRED and selected an allowed alternate payment route.", retry=1, maximum_retries=1)
        recovery_policy = validate_buyer_policy(intent.authorization, products, total, PaymentMethod.CARD)
        recovery_merchant_policy = validate_merchant_policy(self.merchant_policy, products, total)
        self.audit(31, "Policy Engine", "RECOVERY_POLICY_CHECK", "APPROVED" if recovery_policy.approved and recovery_merchant_policy.approved else "BLOCKED", "Full buyer and merchant policy gates rerun before retry.", buyer_approved=recovery_policy.approved, merchant_approved=recovery_merchant_policy.approved, method="CARD")
        if not recovery_policy.approved or not recovery_merchant_policy.approved:
            raise PermissionError("Recovery blocked by policy")

        recovered = DemoPaymentProvider().pay(order_id, total, PaymentMethod.CARD, attempt=2)
        self.audit(34, "Recovery Agent", "ALTERNATIVE_PAYMENT_ATTEMPTED", "RUNNING", "One bounded retry initiated using Card test flow.", retry=1, method="CARD")
        self.audit(38, "Transaction Agent", "PAYMENT_SUCCESSFUL", recovered.status, f"Payment confirmed for ₹{total:,} after safe recovery.", payment_id=recovered.id, amount=total, method="CARD", simulated=True)
        self.audit(41, "Transaction Agent", "ORDER_CONFIRMED", "SUCCESS", "Order confirmed and inventory reservation finalized.", order_id=order_id)
        attribution_source = "CONTEXTUAL_CROSS_SELL" if growth.incremental_revenue else "BASE_ORDER"
        attribution_summary = (
            f"₹{growth.incremental_revenue:,} attributed to the contextual AI cross-sell."
            if growth.incremental_revenue
            else "No incremental revenue attributed; the buyer authorized only the base product."
        )
        self.audit(45, "Measurement Agent", "REVENUE_ATTRIBUTED", "SUCCESS", attribution_summary, base_order_value=selection.product.price, final_order_value=total, incremental_revenue=growth.incremental_revenue, source=attribution_source)

        return DemoResult(
            session_id=self.session_id,
            order_id=order_id,
            status="COMPLETED",
            provider=self.provider.name,
            # The canonical failure/recovery instrument outcomes are deterministic
            # simulation even when a genuine Razorpay test order was created.
            simulated=True,
            base_order_value=selection.product.price,
            final_order_value=total,
            incremental_revenue=growth.incremental_revenue,
            selection=selection,
            growth=growth,
            buyer_policy=buyer_policy,
            merchant_policy=merchant_policy,
            events=self.events,
        )
