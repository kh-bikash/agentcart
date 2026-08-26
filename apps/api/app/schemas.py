from datetime import datetime
from enum import StrEnum
from typing import Annotated, Any

from pydantic import BaseModel, Field, StringConstraints


BuyerRequestText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=1000)]


class PaymentMethod(StrEnum):
    UPI = "UPI"
    CARD = "CARD"


class Product(BaseModel):
    id: str
    name: str
    description: str
    category: str
    price: int = Field(gt=0, description="Minor display unit: INR rupees")
    currency: str = "INR"
    inventory: int = Field(ge=0)
    attributes: dict[str, Any]
    merchant: dict[str, Any] = {"id": "merchant_demo", "return_window_days": 7}


class Budget(BaseModel):
    currency: str = "INR"
    maximum: int = Field(gt=0)


class Authorization(BaseModel):
    max_transaction: int = Field(gt=0)
    approval_threshold: int = Field(gt=0)
    allow_cross_sell: bool = True
    max_cross_sell_value: int = 1000
    max_additional_items: int = 1
    allowed_categories: list[str] = ["mechanical_keyboard", "desk_accessory"]
    allowed_merchants: list[str] = ["merchant_demo"]
    allowed_payment_methods: list[PaymentMethod] = [PaymentMethod.UPI, PaymentMethod.CARD]


class IntentRequest(BaseModel):
    text: BuyerRequestText


class StructuredIntent(BaseModel):
    intent: str = "buy_product"
    category: str
    requirements: dict[str, Any]
    preferences: dict[str, Any] = {}
    budget: Budget
    authorization: Authorization


class SearchRequest(BaseModel):
    intent: StructuredIntent


class RankedProduct(BaseModel):
    product: Product
    match_score: float
    hard_constraints_satisfied: bool
    decision_summary: str


class GrowthDecision(BaseModel):
    recommended_product: Product | None
    incremental_revenue: int = 0
    expected_attach_probability: float = 0
    buyer_budget_after_addition: int
    within_authorization: bool
    decision_summary: str


class PolicyCheck(BaseModel):
    rule: str
    result: str
    detail: str


class PolicyDecision(BaseModel):
    approved: bool
    checks: list[PolicyCheck]
    evaluated_total: int


class MerchantPolicy(BaseModel):
    automatic_upsells: bool = True
    maximum_upsell_percentage: int = 20
    minimum_inventory: int = 2
    maximum_autonomous_order: int = 25000
    allowed_categories: list[str] = ["mechanical_keyboard", "desk_accessory"]
    allow_alternative_payment_recovery: bool = True
    manual_approval_threshold: int = 25000


class AuditEvent(BaseModel):
    id: str
    session_id: str
    actor: str
    event_type: str
    status: str
    summary: str
    metadata: dict[str, Any] = {}
    created_at: datetime
    offset_seconds: int = 0


class PaymentResult(BaseModel):
    id: str
    provider: str
    method: PaymentMethod
    status: str
    reason: str | None = None
    provider_order_id: str
    simulated: bool


class CheckoutRequest(BaseModel):
    intent: StructuredIntent
    product_id: str = Field(min_length=1, max_length=64)
    cross_sell_id: str | None = Field(default=None, min_length=1, max_length=64)


class RazorpayVerificationRequest(BaseModel):
    session_id: str
    razorpay_order_id: str
    razorpay_payment_id: str
    razorpay_signature: str


class DemoResult(BaseModel):
    session_id: str
    order_id: str
    status: str
    provider: str
    simulated: bool
    base_order_value: int
    final_order_value: int
    incremental_revenue: int
    selection: RankedProduct
    growth: GrowthDecision
    buyer_policy: PolicyDecision
    merchant_policy: PolicyDecision
    events: list[AuditEvent]
