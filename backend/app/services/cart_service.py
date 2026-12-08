from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models import Cart, CartItem, Product, User


class ProductUnavailable(Exception):
    pass


class InsufficientStock(Exception):
    pass


def _loaded_cart(db: Session, user_id: int) -> Cart | None:
    return db.scalar(
        select(Cart)
        .where(Cart.user_id == user_id)
        .options(
            selectinload(Cart.items)
            .selectinload(CartItem.product)
            .selectinload(Product.inventory)
        )
    )


def get_cart(db: Session, user: User) -> Cart:
    cart = _loaded_cart(db, user.id)
    if cart is None:
        cart = Cart(user_id=user.id)
        db.add(cart)
        db.commit()
        cart = _loaded_cart(db, user.id)
        assert cart is not None
    return cart


def _stock(product: Product) -> int:
    return product.inventory.quantity if product.inventory else 0


def add_item(
    db: Session, user: User, product_id: int, quantity: int
) -> tuple[CartItem | None, bool]:
    product = db.scalar(
        select(Product)
        .where(Product.id == product_id)
        .options(selectinload(Product.inventory))
    )
    if product is None:
        return None, False
    if not product.is_active:
        raise ProductUnavailable()

    cart = get_cart(db, user)
    item = db.scalar(
        select(CartItem).where(
            CartItem.cart_id == cart.id, CartItem.product_id == product_id
        )
    )
    new_quantity = quantity + (item.quantity if item else 0)
    if new_quantity > _stock(product):
        raise InsufficientStock()

    created = item is None
    if item is None:
        item = CartItem(cart_id=cart.id, product_id=product_id, quantity=quantity)
        db.add(item)
    else:
        item.quantity = new_quantity
    db.commit()
    db.refresh(item)
    return item, created


def update_item(
    db: Session, user: User, item_id: int, quantity: int
) -> CartItem | None:
    item = db.scalar(
        select(CartItem)
        .join(Cart, CartItem.cart_id == Cart.id)
        .where(CartItem.id == item_id, Cart.user_id == user.id)
        .options(selectinload(CartItem.product).selectinload(Product.inventory))
    )
    if item is None:
        return None
    if quantity > _stock(item.product):
        raise InsufficientStock()

    item.quantity = quantity
    db.commit()
    return item


def delete_item(db: Session, user: User, item_id: int) -> bool:
    item = db.scalar(
        select(CartItem)
        .join(Cart, CartItem.cart_id == Cart.id)
        .where(CartItem.id == item_id, Cart.user_id == user.id)
    )
    if item is None:
        return False
    db.delete(item)
    db.commit()
    return True


def item_stock(item: CartItem) -> int:
    inventory = item.product.inventory
    return inventory.quantity if inventory else 0
