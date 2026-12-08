from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models import Cart, CartItem, Inventory, Order, OrderItem, Product, User


class EmptyCart(Exception):
    pass


class InsufficientStock(Exception):
    pass


def checkout(db: Session, user: User, shipping_address: str) -> Order:
    """Convert the user's cart into a paid order in one transaction."""
    try:
        cart = db.scalar(
            select(Cart).where(Cart.user_id == user.id).with_for_update()
        )
        if cart is None:
            raise EmptyCart()

        items = list(
            db.scalars(
                select(CartItem)
                .where(CartItem.cart_id == cart.id)
                .order_by(CartItem.product_id)
                .with_for_update()
            )
        )
        if not items:
            raise EmptyCart()

        product_ids = [item.product_id for item in items]
        products = {
            product.id: product
            for product in db.scalars(
                select(Product).where(Product.id.in_(product_ids))
            )
        }
        inventories = {
            inventory.product_id: inventory
            for inventory in db.scalars(
                select(Inventory)
                .where(Inventory.product_id.in_(product_ids))
                .order_by(Inventory.product_id)
                .with_for_update()
            )
        }

        for item in items:
            product = products.get(item.product_id)
            inventory = inventories.get(item.product_id)
            if product is None or inventory is None or inventory.quantity < item.quantity:
                raise InsufficientStock()

        total = sum(
            (products[item.product_id].price * item.quantity for item in items),
            Decimal("0"),
        )
        order = Order(
            user_id=user.id,
            status="paid",
            total=total,
            shipping_address=shipping_address,
        )
        db.add(order)
        db.flush()

        for item in items:
            product = products[item.product_id]
            db.add(
                OrderItem(
                    order_id=order.id,
                    product_id=product.id,
                    product_name=product.name,
                    unit_price=product.price,
                    quantity=item.quantity,
                )
            )
            inventories[item.product_id].quantity -= item.quantity
            db.delete(item)

        db.commit()
        db.refresh(order)
        return order
    except Exception:
        db.rollback()
        raise


def list_orders(db: Session, user: User) -> list[Order]:
    return list(
        db.scalars(
            select(Order)
            .where(Order.user_id == user.id)
            .options(selectinload(Order.items))
            .order_by(Order.created_at.desc(), Order.id.desc())
        )
    )


def get_order(db: Session, user: User, order_id: int) -> Order | None:
    return db.scalar(
        select(Order)
        .where(Order.id == order_id, Order.user_id == user.id)
        .options(selectinload(Order.items))
    )
