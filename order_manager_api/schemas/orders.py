from datetime import datetime
from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field

from order_manager_api.models.orders import OrderStatus


class OrderItemSchema(BaseModel):
    product_id: int
    amount: int = Field(gt=0)
    price_unit: Decimal


class OrderSchema(BaseModel):
    reseller_id: int
    status: OrderStatus
    description: Optional[str] = None
    order_items: List[OrderItemSchema] = Field(min_length=1)


class OrderUpdateSchema(BaseModel):
    reseller_id: Optional[int] = None
    status: Optional[OrderStatus] = None
    description: Optional[str] = None
    order_items: Optional[List[OrderItemSchema]] = None


class OrderPublicSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    reseller_id: int
    status: OrderStatus
    description: Optional[str] = None
    order_items: List[OrderItemSchema]
    created_at: datetime
    updated_at: datetime


class OrderListPúblicSchema(BaseModel):
    orders: List[OrderPublicSchema]
    offset: int
    limit: int
