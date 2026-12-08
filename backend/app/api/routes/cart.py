from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.base import get_db
from app.models import Cart, CartItem, User
from app.schemas.cart import (
    AddCartItemRequest,
    CartItemResponse,
    CartResponse,
    UpdateCartItemRequest,
)
from app.services import cart_service

router = APIRouter(prefix="/cart", tags=["cart"])


def _item_response(item: CartItem) -> CartItemResponse:
    return CartItemResponse(
        id=item.id,
        product_id=item.product_id,
        name=item.product.name,
        unit_price=item.product.price,
        quantity=item.quantity,
        line_total=item.product.price * item.quantity,
        stock=cart_service.item_stock(item),
    )


def _cart_response(cart: Cart) -> CartResponse:
    items = [_item_response(item) for item in cart.items]
    subtotal = sum((item.line_total for item in items), Decimal("0"))
    return CartResponse(id=cart.id, items=items, subtotal=subtotal)


@router.get("", response_model=CartResponse)
def get_cart(
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> CartResponse:
    return _cart_response(cart_service.get_cart(db, user))


@router.post(
    "/items", response_model=CartItemResponse, status_code=status.HTTP_201_CREATED
)
def add_item(
    payload: AddCartItemRequest,
    response: Response,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> CartItemResponse:
    try:
        item, created = cart_service.add_item(
            db, user, payload.product_id, payload.quantity
        )
    except cart_service.ProductUnavailable:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Product is not available"
        ) from None
    except cart_service.InsufficientStock:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Insufficient stock"
        ) from None

    if item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Product not found"
        )
    if not created:
        response.status_code = status.HTTP_200_OK
    return _item_response(item)


@router.patch("/items/{item_id}", response_model=CartItemResponse)
def update_item(
    item_id: int,
    payload: UpdateCartItemRequest,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> CartItemResponse:
    try:
        item = cart_service.update_item(db, user, item_id, payload.quantity)
    except cart_service.InsufficientStock:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Insufficient stock"
        ) from None

    if item is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Cart item not found"
        )
    return _item_response(item)


@router.delete("/items/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_item(
    item_id: int,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> Response:
    if not cart_service.delete_item(db, user, item_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Cart item not found"
        )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
