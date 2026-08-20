from .schemas import Product, RankedProduct, StructuredIntent


HERO_PRODUCTS = [
    Product(
        id="prod_keyboard_75",
        name="KeyPro 75",
        description="75% wireless mechanical keyboard for focused, programmable workflows.",
        category="mechanical_keyboard",
        price=5499,
        inventory=24,
        attributes={
            "wireless": True,
            "hot_swappable": True,
            "layout": "75%",
            "connectivity": ["Bluetooth", "2.4GHz", "USB-C"],
            "use_cases": ["programming", "gaming"],
            "rgb": True,
        },
    ),
    Product(
        id="prod_keyboard_air68",
        name="AirType 68",
        description="Compact wireless mechanical keyboard with low-profile switches.",
        category="mechanical_keyboard",
        price=4299,
        inventory=18,
        attributes={"wireless": True, "hot_swappable": False, "layout": "68%", "use_cases": ["travel", "writing"]},
    ),
    Product(
        id="prod_keyboard_forge_tkl",
        name="Forge TKL",
        description="Hot-swappable tenkeyless board with wired USB-C connectivity.",
        category="mechanical_keyboard",
        price=4999,
        inventory=9,
        attributes={"wireless": False, "hot_swappable": True, "layout": "TKL", "use_cases": ["programming", "gaming"]},
    ),
    Product(
        id="prod_keyboard_nova96",
        name="Nova 96",
        description="Full-featured wireless hot-swap keyboard with numpad.",
        category="mechanical_keyboard",
        price=6999,
        inventory=7,
        attributes={"wireless": True, "hot_swappable": True, "layout": "96%", "use_cases": ["programming", "finance"]},
    ),
    Product(
        id="prod_wristrest_01",
        name="Memory Foam Wrist Rest",
        description="Low-profile ergonomic wrist support sized for 75% keyboards.",
        category="desk_accessory",
        price=599,
        inventory=64,
        attributes={"complements": ["mechanical_keyboard"], "size": "75%", "material": "memory_foam"},
    ),
]


def _generated_products() -> list[Product]:
    categories = [
        ("mouse", "Flow Mouse", 1799),
        ("headphones", "Pulse Headphones", 3499),
        ("monitor", "Canvas Monitor", 12999),
        ("laptop_accessory", "Lift Laptop Stand", 1299),
        ("webcam", "Frame Webcam", 2699),
        ("usb_hub", "Dock USB-C Hub", 2199),
        ("desk_accessory", "Desk Essential", 799),
    ]
    products: list[Product] = []
    for i in range(1, 10):
        for category, name, base_price in categories:
            products.append(
                Product(
                    id=f"prod_{category}_{i:02d}",
                    name=f"{name} {i}",
                    description=f"Reliable {category.replace('_', ' ')} designed for modern workspaces.",
                    category=category,
                    price=base_price + (i - 1) * 150,
                    inventory=8 + i * 3,
                    attributes={"wireless": i % 2 == 1, "use_cases": ["programming", "office"], "series": i},
                )
            )
    return products


CATALOG = HERO_PRODUCTS + _generated_products()


def get_product(product_id: str) -> Product | None:
    return next((product for product in CATALOG if product.id == product_id), None)


def search_catalog(intent: StructuredIntent) -> list[RankedProduct]:
    ranked: list[RankedProduct] = []
    for product in CATALOG:
        if product.category != intent.category or product.inventory <= 0 or product.price > intent.budget.maximum:
            continue
        hard_pass = all(product.attributes.get(key) == value for key, value in intent.requirements.items() if key != "use_case")
        if not hard_pass:
            continue
        use_case = intent.requirements.get("use_case")
        use_case_match = not use_case or use_case in product.attributes.get("use_cases", [])
        score = 0.86 + (0.05 if use_case_match else 0) + (0.03 if product.inventory >= 10 else 0)
        ranked.append(
            RankedProduct(
                product=product,
                match_score=min(round(score, 2), 0.94),
                hard_constraints_satisfied=True,
                decision_summary=(
                    f"{product.name} satisfies all mandatory requirements and is a strong "
                    f"{use_case or 'general'} match within the buyer's ₹{intent.budget.maximum:,} limit."
                ),
            )
        )
    return sorted(ranked, key=lambda item: (-item.match_score, item.product.price))
