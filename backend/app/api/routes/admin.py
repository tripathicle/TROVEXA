from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.db.base import get_db
from app.models import User
from app.schemas.admin import (
    AdminOrderDetail,
    AdminOrderItemResponse,
    AdminOrderListResponse,
    DashboardResponse,
    InventoryResponse,
    InventoryUpdate,
    OrderStatusUpdate,
)
from app.services import admin_service

router = APIRouter(prefix="/admin", tags=["admin"])


def _order_detail(order) -> AdminOrderDetail:
    return AdminOrderDetail(
        id=order.id,
        status=order.status,
        total=order.total,
        shipping_address=order.shipping_address,
        created_at=order.created_at,
        customer_email=order.user.email,
        items=[
            AdminOrderItemResponse(
                product_id=item.product_id,
                product_name=item.product_name,
                unit_price=item.unit_price,
                quantity=item.quantity,
                line_total=item.unit_price * item.quantity,
            )
            for item in order.items
        ],
    )


def _conflict(exc: admin_service.Conflict) -> HTTPException:
    return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=exc.detail)


def _not_found(exc: admin_service.NotFound) -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=exc.detail)


@router.get("/dashboard", response_model=DashboardResponse)
def dashboard(
    _admin: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> DashboardResponse:
    return DashboardResponse(**admin_service.dashboard(db))


@router.get("/orders", response_model=AdminOrderListResponse)
def list_orders(
    _admin: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
    status_filter: Annotated[
        str | None,
        Query(alias="status", pattern="^(pending|paid|processing|shipped|delivered|cancelled)$"),
    ] = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 12,
) -> AdminOrderListResponse:
    items, total = admin_service.list_orders(
        db, status=status_filter, page=page, page_size=page_size
    )
    return AdminOrderListResponse(
        items=[_order_detail(order) for order in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.patch("/orders/{order_id}", response_model=AdminOrderDetail)
def update_order_status(
    order_id: int,
    payload: OrderStatusUpdate,
    _admin: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> AdminOrderDetail:
    try:
        order = admin_service.update_order_status(db, order_id, payload.status)
    except admin_service.NotFound as exc:
        raise _not_found(exc) from None
    except admin_service.Conflict as exc:
        raise _conflict(exc) from None
    return _order_detail(order)


@router.patch("/products/{product_id}/inventory", response_model=InventoryResponse)
def update_inventory(
    product_id: int,
    payload: InventoryUpdate,
    _admin: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
) -> InventoryResponse:
    try:
        inventory = admin_service.update_inventory(db, product_id, payload.quantity)
    except admin_service.NotFound as exc:
        raise _not_found(exc) from None
    except admin_service.Conflict as exc:
        raise _conflict(exc) from None
    return InventoryResponse(product_id=inventory.product_id, quantity=inventory.quantity)
