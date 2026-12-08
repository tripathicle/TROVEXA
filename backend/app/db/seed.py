"""Development-only fixtures for TROVEXA.

Run with ``python -m app.db.seed``. Never run against production: the function
refuses when the environment is ``production`` because the fixtures contain
known passwords and intentionally fake lab secrets.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import hash_password
from app.db.base import SessionLocal
from app.models import (
    Cart,
    CartItem,
    Category,
    Inventory,
    LabItem,
    LabNote,
    Product,
    Role,
    User,
)

_DEV_PASSWORD = "Customer123!Pass"


def _get_or_create[Model](
    db: Session,
    model: type[Model],
    *,
    defaults: dict[str, Any] | None = None,
    **filters: Any,
) -> Model:
    """Return the unique row matching all filters, creating it if absent."""
    existing = db.scalar(select(model).filter_by(**filters))
    if existing is not None:
        return existing
    row = model(**filters, **(defaults or {}))
    db.add(row)
    db.flush()
    return row


def seed_development_data(db: Session, environment: str | None = None) -> None:
    """Create idempotent demo data for local development and staging."""
    env = environment or get_settings().environment
    if env == "production":
        raise RuntimeError("Refusing to seed development fixtures in production")

    password_hash = hash_password(_DEV_PASSWORD)

    customer_role = _get_or_create(
        db, Role, name="customer", defaults={"description": "Standard storefront customer"}
    )
    admin_role = _get_or_create(
        db, Role, name="admin", defaults={"description": "Store administrator"}
    )

    admin = _get_or_create(
        db,
        User,
        email="admin@trovexa.dev",
        defaults={
            "password_hash": password_hash,
            "full_name": "Admin User",
            "role_id": admin_role.id,
        },
    )
    customer = _get_or_create(
        db,
        User,
        email="customer@trovexa.dev",
        defaults={
            "password_hash": password_hash,
            "full_name": "Casey Customer",
            "role_id": customer_role.id,
        },
    )
    _get_or_create(
        db,
        User,
        email="other@trovexa.dev",
        defaults={
            "password_hash": password_hash,
            "full_name": "Ollie Other",
            "role_id": customer_role.id,
        },
    )

    categories: dict[str, Category] = {}
    for name, slug, description in (
        ("Audio", "audio", "Headphones, speakers, and recording gear"),
        ("Computing", "computing", "Keyboards, mice, and displays"),
        ("Home & Kitchen", "home", "Everyday home essentials"),
        ("Fitness", "fitness", "Training and recovery gear"),
    ):
        categories[slug] = _get_or_create(
            db,
            Category,
            slug=slug,
            defaults={"name": name, "description": description},
        )

    product_rows = (
        (
            "aurora-wireless-headphones",
            "audio",
            "Aurora Wireless Headphones",
            "129.99",
            "Over-ear ANC headphones with 30-hour battery life.",
        ),
        (
            "pulse-bluetooth-speaker",
            "audio",
            "Pulse Bluetooth Speaker",
            "59.99",
            "Portable IPX7 speaker with punchy bass.",
        ),
        (
            "echo-studio-microphone",
            "audio",
            "Echo Studio Microphone",
            "89.50",
            "USB condenser microphone for streaming.",
        ),
        (
            "nimbus-mechanical-keyboard",
            "computing",
            "Nimbus Mechanical Keyboard",
            "149.00",
            "Hot-swappable 75% keyboard with tactile switches.",
        ),
        (
            "vector-ergonomic-mouse",
            "computing",
            "Vector Ergonomic Mouse",
            "49.99",
            "Vertical mouse with adjustable DPI.",
        ),
        (
            "lumen-27-monitor",
            "computing",
            "Lumen 27-inch Monitor",
            "279.99",
            "QHD IPS display with USB-C power delivery.",
        ),
        (
            "ember-ceramic-mug-set",
            "home",
            "Ember Ceramic Mug Set",
            "34.99",
            "Set of four stoneware mugs.",
        ),
        (
            "halo-desk-lamp",
            "home",
            "Halo Desk Lamp",
            "42.50",
            "Dimmable LED lamp with warm and cool modes.",
        ),
        (
            "drift-weighted-blanket",
            "home",
            "Drift Weighted Blanket",
            "89.99",
            "Breathable 15 lb cotton weighted blanket.",
        ),
        (
            "sprint-smart-watch",
            "fitness",
            "Sprint Smart Watch",
            "199.99",
            "GPS watch with heart-rate and sleep tracking.",
        ),
        (
            "grip-resistance-band-kit",
            "fitness",
            "Grip Resistance Band Kit",
            "24.99",
            "Five resistance levels with door anchor.",
        ),
        (
            "flow-yoga-mat",
            "fitness",
            "Flow Yoga Mat",
            "39.95",
            "Non-slip 6 mm mat with alignment marks.",
        ),
    )
    products: list[Product] = []
    for slug, category_slug, name, price, description in product_rows:
        product = _get_or_create(
            db,
            Product,
            slug=slug,
            defaults={
                "category_id": categories[category_slug].id,
                "name": name,
                "description": description,
                "price": Decimal(price),
                "image_url": f"/images/products/{slug}.jpg",
            },
        )
        products.append(product)
        _get_or_create(db, Inventory, product_id=product.id, defaults={"quantity": 40})

    cart = db.scalar(select(Cart).where(Cart.user_id == customer.id))
    if cart is None:
        cart = Cart(user_id=customer.id)
        db.add(cart)
        db.flush()

    customer.cart = cart
    aurora = products[0]
    _get_or_create(
        db,
        CartItem,
        cart_id=cart.id,
        product_id=aurora.id,
        defaults={"quantity": 1},
    )

    _get_or_create(
        db,
        LabItem,
        owner_id=admin.id,
        name="Admin demo API key",
        defaults={"secret_note": "DEV-ONLY fake key: sk_lab_admin_0000"},
    )
    _get_or_create(
        db,
        LabItem,
        owner_id=customer.id,
        name="Customer saved draft",
        defaults={"secret_note": "DEV-ONLY title: Quarterly gift ideas"},
    )
    _get_or_create(
        db,
        LabNote,
        author_id=customer.id,
        content="DEV-ONLY note demonstrating per-user object ownership.",
    )

    db.commit()


def main() -> None:
    with SessionLocal() as db:
        seed_development_data(db)
    print("Seeded development fixtures.")


if __name__ == "__main__":
    main()
