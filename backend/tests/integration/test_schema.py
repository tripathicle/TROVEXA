from sqlalchemy import Engine, inspect

REQUIRED_TABLES = {
    "roles",
    "users",
    "refresh_tokens",
    "auth_events",
    "categories",
    "products",
    "inventory",
    "carts",
    "cart_items",
    "orders",
    "order_items",
    "reviews",
    "lab_items",
    "lab_notes",
}


def test_required_tables_exist(engine: Engine) -> None:
    inspector = inspect(engine)
    names = set(inspector.get_table_names())
    assert REQUIRED_TABLES <= names


def test_user_email_is_unique(engine: Engine) -> None:
    inspector = inspect(engine)
    unique_column_sets = {
        tuple(constraint["column_names"])
        for constraint in inspector.get_unique_constraints("users")
    }
    unique_indexes = {
        tuple(index["column_names"])
        for index in inspector.get_indexes("users")
        if index.get("unique")
    }
    assert ("email",) in unique_column_sets | unique_indexes


def test_review_is_unique_per_user_and_product(engine: Engine) -> None:
    inspector = inspect(engine)
    unique_column_sets = {
        tuple(constraint["column_names"])
        for constraint in inspector.get_unique_constraints("reviews")
    }
    unique_indexes = {
        tuple(index["column_names"])
        for index in inspector.get_indexes("reviews")
        if index.get("unique")
    }
    assert ("user_id", "product_id") in unique_column_sets | unique_indexes


def test_order_items_keep_product_reference(engine: Engine) -> None:
    inspector = inspect(engine)
    foreign_keys = inspector.get_foreign_keys("order_items")
    assert any(
        fk["constrained_columns"] == ["product_id"]
        and fk["referred_table"] == "products"
        for fk in foreign_keys
    )


def test_inventory_has_non_negative_check(engine: Engine) -> None:
    inspector = inspect(engine)
    checks = inspector.get_check_constraints("inventory")
    expressions = " ".join(check.get("sqltext", "") for check in checks).lower()
    assert "quantity" in expressions and ">= 0" in expressions


def test_orders_have_user_created_index(engine: Engine) -> None:
    inspector = inspect(engine)
    indexes = inspector.get_indexes("orders")
    assert any(index["column_names"] == ["user_id", "created_at"] for index in indexes)
