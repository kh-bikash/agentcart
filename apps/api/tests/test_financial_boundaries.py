from app.catalog import get_product, search_catalog
from app.config import Settings
from app.demo import DemoOrchestrator, parse_intent, recommend_cross_sell
from app.policies import validate_buyer_policy, validate_merchant_policy
from app.schemas import Authorization, MerchantPolicy, PaymentMethod


def products():
    keyboard = get_product("prod_keyboard_75")
    wrist_rest = get_product("prod_wristrest_01")
    assert keyboard and wrist_rest
    return keyboard, wrist_rest


def test_transaction_below_budget_passes():
    keyboard, wrist_rest = products()
    decision = validate_buyer_policy(Authorization(max_transaction=6500, approval_threshold=6500), [keyboard, wrist_rest], 6098, PaymentMethod.UPI)
    assert decision.approved


def test_transaction_above_budget_fails():
    keyboard, wrist_rest = products()
    decision = validate_buyer_policy(Authorization(max_transaction=6000, approval_threshold=6000), [keyboard, wrist_rest], 6098, PaymentMethod.UPI)
    assert not decision.approved
    assert next(check for check in decision.checks if check.rule == "MAX_SPEND").result == "FAIL"


def test_cross_sell_disabled_blocks_recommendation():
    intent = parse_intent("wireless hot-swappable keyboard for programming under 6500")
    intent.authorization.allow_cross_sell = False
    selection = type("Selection", (), {"product": products()[0]})()
    assert recommend_cross_sell(selection, intent).recommended_product is None


def test_unmentioned_features_are_not_converted_into_false_hard_requirements():
    intent = parse_intent("wireless keyboard under 6500")
    eligible_ids = {item.product.id for item in search_catalog(intent)}

    assert "hot_swappable" not in intent.requirements
    assert "prod_keyboard_75" in eligible_ids
    assert "prod_keyboard_air68" in eligible_ids


def test_intent_parser_recognizes_catalog_categories_and_bounds_authorization():
    intent = parse_intent("I need a monitor for programming under 15000")

    assert intent.category == "monitor"
    assert intent.budget.maximum == 15000
    assert intent.authorization.max_transaction == 15000
    assert intent.authorization.allowed_categories == ["monitor", "desk_accessory"]
    assert search_catalog(intent)


def test_cross_sell_exceeding_configured_amount_fails():
    keyboard, wrist_rest = products()
    authorization = Authorization(max_transaction=6500, approval_threshold=6500, max_cross_sell_value=500)
    decision = validate_buyer_policy(authorization, [keyboard, wrist_rest], 6098, PaymentMethod.UPI)
    assert not decision.approved


def test_inventory_unavailable_prevents_payment():
    keyboard, wrist_rest = products()
    keyboard = keyboard.model_copy(update={"inventory": 0})
    decision = validate_merchant_policy(MerchantPolicy(), [keyboard, wrist_rest], 6098)
    assert not decision.approved


def test_failed_payment_triggers_recovery():
    result = DemoOrchestrator(Settings()).run()
    event_types = [event.event_type for event in result.events]
    assert "PAYMENT_FAILED" in event_types
    assert "RECOVERY_STARTED" in event_types


def test_recovery_reruns_policy_validation():
    result = DemoOrchestrator(Settings()).run()
    event_types = [event.event_type for event in result.events]
    assert "RECOVERY_POLICY_CHECK" in event_types
    recovery_check = next(event for event in result.events if event.event_type == "RECOVERY_POLICY_CHECK")
    assert recovery_check.metadata["buyer_approved"] is True
    assert recovery_check.metadata["merchant_approved"] is True


def test_maximum_retry_count_enforced():
    result = DemoOrchestrator(Settings()).run()
    attempts = [event for event in result.events if event.event_type == "ALTERNATIVE_PAYMENT_ATTEMPTED"]
    assert len(attempts) == 1
    assert result.status == "COMPLETED"


def test_successful_payment_creates_audit_event():
    result = DemoOrchestrator(Settings()).run()
    assert any(event.event_type == "PAYMENT_SUCCESSFUL" for event in result.events)


def test_incremental_revenue_correctly_calculated():
    result = DemoOrchestrator(Settings()).run()
    assert result.incremental_revenue == 599
    assert result.final_order_value - result.base_order_value == result.incremental_revenue
