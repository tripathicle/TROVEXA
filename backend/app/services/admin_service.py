from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.models import CartItem, Category, Inventory, Order, OrderItem, Product

ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    "pending": {"paid", "processing", "cancelled"},
    "paid": {"processing", "shipped", "cancelled"},
    "processing": {"shipped", "cancelled"},
    "shipped": {"delivered"},
    "delivered": set(),
    "cancelled": set(),
}


class Conflict(Exception):
    def __init__(self, detail: str) -> None:
        self.detail = detail


class NotFound(Exception):
    def __init__(self, detail: str) -> None:
        self.detail = detail


def dashboard(db: Session) -> dict[str, object]:
    statuses = ["pending", "paid", "processing", "shipped", "delivered", "cancelled"]
    rows = db.execute(select(Order.status, func.count()).group_by(Order.status)).all()
    by_status = {status: 0 for status in statuses}
    for status, count in rows:
        by_status[status] = int(count)
    revenue = (
        db.scalar(select(func.coalesce(func.sum(Order.total), 0)).where(Order.status == "paid"))
        or Decimal("0.00")
    )
    return {
        "product_count": db.scalar(select(func.count()).select_from(Product)) or 0,
        "order_count": db.scalar(select(func.count()).select_from(Order)) or 0,
        "low_stock_count": db.scalar(
            select(func.count()).select_from(Inventory).where(Inventory.quantity < 5)
        )
        or 0,
        "orders_by_status": by_status,
        "revenue": Decimal(revenue),
    }


def list_orders(
    db: Session, *, status: str | None, page: int, page_size: int
) -> tuple[list[Order], int]:
    stmt = (
        select(Order)
        .options(selectinload(Order.items), selectinload(Order.user))
        .order_by(Order.created_at.desc(), Order.id.desc())
    )
    count_stmt = select(func.count()).select_from(Order)
    if status:
        stmt = stmt.where(Order.status == status)
        count_stmt = count_stmt.where(Order.status == status)
    total = db.scalar(count_stmt) or 0
    items = list(db.scalars(stmt.offset((page - 1) * page_size).limit(page_size)))
    return items, total


def update_order_status(db: Session, order_id: int, status: str) -> Order:
    order = db.scalar(
        select(Order)
        .where(Order.id == order_id)
        .options(selectinload(Order.items), selectinload(Order.user))
    )
    if order is None:
        raise NotFound("Order not found")
    allowed = ALLOWED_TRANSITIONS.get(order.status, set())
    if status not in allowed:
        raise Conflict(f"Cannot transition order from {order.status} to {status}")
    order.status = status
    db.commit()
    db.refresh(order)
    return order


def create_product(
    db: Session,
    *,
    category_id: int,
    name: str,
    slug: str,
    description: str,
    price: Decimal,
    image_url: str | None,
    stock: int,
) -> Product:
    if db.get(Category, category_id) is None:
        raise NotFound("Category not found")
    product = Product(
        category_id=category_id,
        name=name,
        slug=slug,
        description=description,
        price=price,
        image_url=image_url,
        is_active=True,
    )
    db.add(product)
    try:
        db.flush()
        db.add(Inventory(product_id=product.id, quantity=stock))
        db.commit()
    except IntegrityError:
        db.rollback()
        raise Conflict("Product slug already exists") from None
    db.refresh(product)
    return product


def update_product(
    db: Session,
    product_id: int,
    *,
    category_id: int,
    name: str,
    slug: str,
    description: str,
    price: Decimal,
    image_url: str | None,
) -> Product:
    product = db.get(Product, product_id)
    if product is None:
        raise NotFound("Product not found")
    if db.get(Category, category_id) is None:
        raise NotFound("Category not found")
    product.category_id = category_id
    product.name = name
    product.slug = slug
    product.description = description
    product.price = price
    product.image_url = image_url
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise Conflict("Product slug already exists") from None
    db.refresh(product)
    return product


def delete_product(db: Session, product_id: int) -> None:
    product = db.get(Product, product_id)
    if product is None:
        raise NotFound("Product not found")
    referenced = db.scalar(
        select(func.count()).select_from(OrderItem).where(OrderItem.product_id == product_id)
    )
    if referenced:
        raise Conflict("Product is referenced by order items and cannot be deleted")
    for item in db.scalars(select(CartItem).where(CartItem.product_id == product_id)):
        db.delete(item)
    db.delete(product)
    db.commit()


def update_inventory(db: Session, product_id: int, quantity: int) -> Inventory:
    inventory = db.scalar(select(Inventory).where(Inventory.product_id == product_id))
    if inventory is None:
        raise NotFound("Product not found")
    if quantity < inventory.reserved:
        raise Conflict("Quantity cannot be below reserved stock")
    inventory.quantity = quantity
    db.commit()
    db.refresh(inventory)
    return inventory


def create_category(
    db: Session, *, name: str, slug: str, description: str | None
) -> Category:
    category = Category(name=name, slug=slug, description=description)
    db.add(category)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise Conflict("Category name or slug already exists") from None
    db.refresh(category)
    return category


def update_category(
    db: Session, category_id: int, *, name: str, slug: str, description: str | None
) -> Category:
    category = db.get(Category, category_id)
    if category is None:
        raise NotFound("Category not found")
    category.name = name
    category.slug = slug
    category.description = description
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise Conflict("Category name or slug already exists") from None
    db.refresh(category)
    return category


def delete_category(db: Session, category_id: int) -> None:
    category = db.get(Category, category_id)
    if category is None:
        raise NotFound("Category not found")
    referenced = db.scalar(
        select(func.count()).select_from(Product).where(Product.category_id == category_id)
    )
    if referenced:
        raise Conflict("Category is referenced by products and cannot be deleted")
    db.delete(category)
    db.commit()
