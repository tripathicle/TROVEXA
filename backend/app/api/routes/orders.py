from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.base import get_db
from app.models import Order, User
from app.schemas.order import CreateOrderRequest, OrderDetail, OrderItemResponse
from app.services import order_service

router = APIRouter(prefix="/orders", tags=["orders"])


def _order_detail(order: Order) -> OrderDetail:
    return OrderDetail(
        id=order.id,
        status=order.status,
        total=order.total,
        shipping_address=order.shipping_address,
        created_at=order.created_at,
        items=[
            OrderItemResponse(
                product_id=item.product_id,
                product_name=item.product_name,
                unit_price=item.unit_price,
                quantity=item.quantity,
                line_total=item.unit_price * item.quantity,
            )
            for item in order.items
        ],
    )


@router.post("", response_model=OrderDetail, status_code=status.HTTP_201_CREATED)
def create_order(
    payload: CreateOrderRequest,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> OrderDetail:
    try:
        order = order_service.checkout(db, user, payload.shipping_address)
    except order_service.EmptyCart:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Cart is empty"
        ) from None
    except order_service.InsufficientStock:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Insufficient stock"
        ) from None
    return _order_detail(order)


@router.get("", response_model=list[OrderDetail])
def list_orders(
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> list[OrderDetail]:
    return [_order_detail(order) for order in order_service.list_orders(db, user)]


@router.get("/{order_id}", response_model=OrderDetail)
def get_order(
    order_id: int,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> OrderDetail:
    order = order_service.get_order(db, user, order_id)
    if order is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Order not found"
        )
    return _order_detail(order)
