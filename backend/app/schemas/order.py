from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field, field_validator


class CreateOrderRequest(BaseModel):
    shipping_address: str = Field(min_length=5, max_length=500)

    @field_validator("shipping_address")
    @classmethod
    def _strip_address(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 5:
            raise ValueError("Shipping address must be at least 5 characters")
        return value


class OrderItemResponse(BaseModel):
    product_id: int
    product_name: str
    unit_price: Decimal
    quantity: int
    line_total: Decimal


class OrderDetail(BaseModel):
    id: int
    status: str
    total: Decimal
    shipping_address: str
    created_at: datetime
    items: list[OrderItemResponse]
