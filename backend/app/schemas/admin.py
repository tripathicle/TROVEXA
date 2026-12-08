from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field

OrderStatus = Literal[
    "pending", "paid", "processing", "shipped", "delivered", "cancelled"
]


class DashboardResponse(BaseModel):
    product_count: int
    order_count: int
    low_stock_count: int
    orders_by_status: dict[str, int]
    revenue: Decimal


class AdminOrderItemResponse(BaseModel):
    product_id: int
    product_name: str
    unit_price: Decimal
    quantity: int
    line_total: Decimal


class AdminOrderDetail(BaseModel):
    id: int
    status: str
    total: Decimal
    shipping_address: str
    created_at: datetime
    customer_email: str
    items: list[AdminOrderItemResponse]


class AdminOrderListResponse(BaseModel):
    items: list[AdminOrderDetail]
    total: int
    page: int
    page_size: int


class OrderStatusUpdate(BaseModel):
    status: OrderStatus


class ProductPayload(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    slug: str = Field(
        min_length=1, max_length=200, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$"
    )
    category_id: int
    description: str = Field(default="", max_length=5000)
    price: Decimal = Field(ge=0, max_digits=10, decimal_places=2)
    image_url: str | None = Field(default=None, max_length=500)
    stock: int = Field(default=0, ge=0)


class AdminProductResponse(BaseModel):
    id: int
    name: str
    slug: str
    category_id: int
    description: str
    price: Decimal
    image_url: str | None
    stock: int


class CategoryPayload(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    slug: str = Field(
        min_length=1, max_length=80, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$"
    )
    description: str | None = Field(default=None, max_length=500)


class InventoryUpdate(BaseModel):
    quantity: int = Field(ge=0)


class InventoryResponse(BaseModel):
    product_id: int
    quantity: int
