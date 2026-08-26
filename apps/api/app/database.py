from datetime import UTC, datetime, timedelta
from typing import Iterable

from sqlalchemy import create_engine, delete, event, select, text
from sqlalchemy.orm import Session, sessionmaker

from .catalog import CATALOG
from .config import get_settings
from .models import (
    AgentDecision,
    AgentRun,
    AuditEvent as DBAuditEvent,
    Base,
    BuyerAuthorization,
    BuyerSession,
    Cart,
    CartItem,
    CommerceOrder,
    Inventory,
    Merchant,
    Payment,
    Policy,
    Product as DBProduct,
    Quote,
    RevenueAttribution,
)
from .schemas import Authorization, DemoResult, MerchantPolicy


settings = get_settings()
engine_kwargs = {"pool_pre_ping": True}
if settings.database_url.startswith("sqlite"):
    engine_kwargs["connect_args"] = {"check_same_thread": False}
engine = create_engine(settings.database_url, **engine_kwargs)
if settings.database_url.startswith("sqlite"):
    @event.listens_for(engine, "connect")
    def _enable_sqlite_foreign_keys(dbapi_connection, _):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()
SessionFactory = sessionmaker(bind=engine, expire_on_commit=False)


def database_readiness() -> str:
    """Prove the configured persistence boundary is reachable without leaking its URL."""
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
    return engine.dialect.name


def init_database() -> None:
    Base.metadata.create_all(engine)
    with SessionFactory.begin() as session:
        if not session.get(Merchant, "merchant_demo"):
            session.add(Merchant(id="merchant_demo", name="Demo Electronics", razorpay_account_mode="test"))
        existing_products = set(session.scalars(select(DBProduct.id)).all())
        products_to_seed = []
        for product in CATALOG:
            if product.id in existing_products:
                continue
            session.add(
                DBProduct(
                    id=product.id,
                    merchant_id=product.merchant["id"],
                    name=product.name,
                    category=product.category,
                    description=product.description,
                    price=product.price,
                    currency=product.currency,
                    attributes=product.attributes,
                )
            )
            products_to_seed.append(product)
        # Product and Inventory deliberately have no ORM relationship, so make the
        # foreign-key ordering explicit for databases that enforce constraints.
        session.flush()
        for product in products_to_seed:
            session.add(Inventory(product_id=product.id, available=product.inventory, reserved=0, version=1))
        if not session.scalar(select(Policy).where(Policy.id == "policy_merchant_demo")):
            session.add(
                Policy(
                    id="policy_merchant_demo",
                    merchant_id="merchant_demo",
                    policy_type="MERCHANT_AUTONOMY",
                    rules=MerchantPolicy().model_dump(mode="json"),
                    version=1,
                )
            )


class CommerceRepository:
    def save_demo(
        self,
        result: DemoResult,
        raw_request: str,
        authorization: Authorization | None = None,
    ) -> None:
        now = datetime.now(UTC)
        authorization = authorization or Authorization(max_transaction=6500, approval_threshold=6500)
        with SessionFactory.begin() as session:
            if session.get(BuyerSession, result.session_id):
                return
            session.add(
                BuyerSession(
                    id=result.session_id,
                    merchant_id="merchant_demo",
                    raw_intent=raw_request,
                    status=result.status,
                    result_snapshot=result.model_dump(mode="json"),
                )
            )
            session.flush()
            session.add(
                BuyerAuthorization(
                    id=f"auth_{result.session_id}",
                    session_id=result.session_id,
                    currency="INR",
                    max_spend=authorization.max_transaction,
                    approval_threshold=authorization.approval_threshold,
                    allow_cross_sell=authorization.allow_cross_sell,
                    max_cross_sell_value=authorization.max_cross_sell_value,
                    allowed_categories=authorization.allowed_categories,
                    allowed_payment_methods=[method.value for method in authorization.allowed_payment_methods],
                    expires_at=now + timedelta(minutes=15),
                )
            )
            session.add(
                Quote(
                    id=f"quote_{result.session_id}",
                    session_id=result.session_id,
                    total=result.final_order_value,
                    currency="INR",
                    expires_at=now + timedelta(minutes=5),
                )
            )
            cart_id = f"cart_{result.session_id}"
            session.add(Cart(id=cart_id, session_id=result.session_id, total=result.final_order_value))
            session.flush()
            session.add(
                CartItem(
                    id=f"item_base_{result.session_id}",
                    cart_id=cart_id,
                    product_id=result.selection.product.id,
                    quantity=1,
                    unit_price=result.base_order_value,
                    attribution_source="BUYER_INTENT",
                )
            )
            if result.growth.recommended_product:
                session.add(
                    CartItem(
                        id=f"item_growth_{result.session_id}",
                        cart_id=cart_id,
                        product_id=result.growth.recommended_product.id,
                        quantity=1,
                        unit_price=result.incremental_revenue,
                        attribution_source="CONTEXTUAL_CROSS_SELL",
                    )
                )
            session.add(
                CommerceOrder(
                    id=result.order_id,
                    session_id=result.session_id,
                    provider_order_id=result.order_id,
                    amount=result.final_order_value,
                    status=result.status,
                )
            )
            session.flush()
            failed = next((event for event in result.events if event.event_type == "PAYMENT_FAILED"), None)
            successful = next((event for event in result.events if event.event_type == "PAYMENT_SUCCESSFUL"), None)
            session.add(
                Payment(
                    id=str((failed.metadata.get("payment_id") if failed else None) or f"pay_failed_{result.session_id}"),
                    order_id=result.order_id,
                    provider_payment_id=str(failed.metadata.get("payment_id")) if failed and failed.metadata.get("payment_id") else None,
                    method="UPI",
                    status="FAILED",
                    attempt=1,
                    failure_code="AUTHORIZATION_EXPIRED",
                )
            )
            session.add(
                Payment(
                    id=str((successful.metadata.get("payment_id") if successful else None) or f"pay_success_{result.session_id}"),
                    order_id=result.order_id,
                    provider_payment_id=str(successful.metadata.get("payment_id")) if successful and successful.metadata.get("payment_id") else None,
                    method="CARD",
                    status="SUCCESS",
                    attempt=2,
                    failure_code=None,
                )
            )
            actors = sorted({event.actor for event in result.events})
            for index, actor in enumerate(actors):
                session.add(AgentRun(id=f"run_{index}_{result.session_id}", session_id=result.session_id, agent_type=actor, status="SUCCESS"))
            session.add(
                AgentDecision(
                    id=f"decision_selection_{result.session_id}",
                    session_id=result.session_id,
                    agent_type="Catalog Agent",
                    decision_type="PRODUCT_SELECTION",
                    selected_option={"product_id": result.selection.product.id, "price": result.base_order_value},
                    decision_summary=result.selection.decision_summary,
                    confidence=result.selection.match_score,
                )
            )
            session.add(
                AgentDecision(
                    id=f"decision_growth_{result.session_id}",
                    session_id=result.session_id,
                    agent_type="Merchant Growth Agent",
                    decision_type="CROSS_SELL",
                    selected_option={"product_id": result.growth.recommended_product.id if result.growth.recommended_product else None, "incremental_revenue": result.incremental_revenue},
                    decision_summary=result.growth.decision_summary,
                    confidence=result.growth.expected_attach_probability,
                )
            )
            for event in result.events:
                session.add(
                    DBAuditEvent(
                        id=event.id,
                        session_id=result.session_id,
                        actor=event.actor,
                        event_type=event.event_type,
                        status=event.status,
                        summary=event.summary,
                        event_metadata={**event.metadata, "offset_seconds": event.offset_seconds},
                        created_at=event.created_at,
                    )
                )
            session.add(
                RevenueAttribution(
                    order_id=result.order_id,
                    base_order_value=result.base_order_value,
                    final_order_value=result.final_order_value,
                    incremental_revenue=result.incremental_revenue,
                    source="CONTEXTUAL_CROSS_SELL" if result.incremental_revenue else "BASE_ORDER",
                )
            )

    def get_demo(self, session_id: str) -> DemoResult | None:
        with SessionFactory() as session:
            record = session.get(BuyerSession, session_id)
            if not record or not record.result_snapshot:
                return None
            return DemoResult.model_validate(record.result_snapshot)

    def list_demos(self) -> list[DemoResult]:
        with SessionFactory() as session:
            snapshots = session.scalars(
                select(BuyerSession.result_snapshot).where(BuyerSession.result_snapshot.is_not(None)).order_by(BuyerSession.created_at.desc())
            ).all()
            return [DemoResult.model_validate(snapshot) for snapshot in snapshots]

    def reset_demo_data(self) -> None:
        with SessionFactory.begin() as session:
            for model in (RevenueAttribution, DBAuditEvent, AgentDecision, AgentRun, Payment, CartItem, CommerceOrder, Cart, Quote, BuyerAuthorization, BuyerSession):
                session.execute(delete(model))

    def get_merchant_policy(self) -> MerchantPolicy:
        with SessionFactory() as session:
            policy = session.get(Policy, "policy_merchant_demo")
            return MerchantPolicy.model_validate(policy.rules) if policy else MerchantPolicy()

    def save_merchant_policy(self, value: MerchantPolicy) -> None:
        with SessionFactory.begin() as session:
            policy = session.get(Policy, "policy_merchant_demo")
            if policy:
                policy.rules = value.model_dump(mode="json")
                policy.version += 1
            else:
                session.add(Policy(id="policy_merchant_demo", merchant_id="merchant_demo", policy_type="MERCHANT_AUTONOMY", rules=value.model_dump(mode="json"), version=1))


repository = CommerceRepository()
