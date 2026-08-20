from .schemas import Authorization, MerchantPolicy, PaymentMethod, PolicyCheck, PolicyDecision, Product


def validate_buyer_policy(
    authorization: Authorization,
    products: list[Product],
    total: int,
    payment_method: PaymentMethod,
) -> PolicyDecision:
    additional_value = sum(product.price for product in products[1:])
    checks = [
        PolicyCheck(rule="MAX_SPEND", result="PASS" if total <= authorization.max_transaction else "FAIL", detail=f"₹{total:,} of ₹{authorization.max_transaction:,} authorized"),
        PolicyCheck(rule="APPROVAL_THRESHOLD", result="PASS" if total <= authorization.approval_threshold else "FAIL", detail="No human approval required" if total <= authorization.approval_threshold else "Human approval required"),
        PolicyCheck(rule="CROSS_SELL_PERMISSION", result="PASS" if len(products) == 1 or authorization.allow_cross_sell else "FAIL", detail="Cross-sell permitted" if authorization.allow_cross_sell else "Cross-sell disabled"),
        PolicyCheck(rule="CROSS_SELL_LIMIT", result="PASS" if additional_value <= authorization.max_cross_sell_value else "FAIL", detail=f"₹{additional_value:,} of ₹{authorization.max_cross_sell_value:,} additional value"),
        PolicyCheck(rule="CATEGORY_ALLOWED", result="PASS" if all(p.category in authorization.allowed_categories for p in products) else "FAIL", detail="All product categories allowed"),
        PolicyCheck(rule="MERCHANT_TRUST", result="PASS" if all(p.merchant["id"] in authorization.allowed_merchants for p in products) else "FAIL", detail="Merchant is trusted"),
        PolicyCheck(rule="PAYMENT_METHOD", result="PASS" if payment_method in authorization.allowed_payment_methods else "FAIL", detail=f"{payment_method.value} is allowed"),
    ]
    return PolicyDecision(approved=all(check.result == "PASS" for check in checks), checks=checks, evaluated_total=total)

def validate_merchant_policy(policy: MerchantPolicy, products: list[Product], total: int) -> PolicyDecision:
    base_value = products[0].price
    extra_value = sum(product.price for product in products[1:])
    upsell_pct = (extra_value / base_value * 100) if base_value else 0
    checks = [
        PolicyCheck(rule="INVENTORY_AVAILABLE", result="PASS" if all(product.inventory >= policy.minimum_inventory for product in products) else "FAIL", detail=f"Minimum {policy.minimum_inventory} units required"),
        PolicyCheck(rule="AUTO_UPSELL", result="PASS" if len(products) == 1 or policy.automatic_upsells else "FAIL", detail="Automatic cross-sell allowed"),
        PolicyCheck(rule="UPSELL_PERCENTAGE", result="PASS" if upsell_pct <= policy.maximum_upsell_percentage else "FAIL", detail=f"{upsell_pct:.1f}% of base order"),
        PolicyCheck(rule="MAXIMUM_ORDER", result="PASS" if total <= policy.maximum_autonomous_order else "FAIL", detail=f"₹{total:,} of ₹{policy.maximum_autonomous_order:,} merchant limit"),
        PolicyCheck(rule="PRODUCT_ELIGIBILITY", result="PASS" if all(product.category in policy.allowed_categories for product in products) else "FAIL", detail="All products eligible"),
    ]
    return PolicyDecision(approved=all(check.result == "PASS" for check in checks), checks=checks, evaluated_total=total)
