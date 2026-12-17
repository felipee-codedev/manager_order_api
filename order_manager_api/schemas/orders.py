from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field

from order_manager_api.models.orders import OrderStatus
from order_manager_api.schemas.orders_items import (
    OrderItemPublicSchema,
    OrderItemSchema,
)


class OrderSchema(BaseModel):
    reseller_id: int
    status: OrderStatus
    description: Optional[str] = None
    order_items: List[OrderItemSchema] = Field(min_length=1)


class OrderUpdateSchema(BaseModel):
    status: Optional[OrderStatus] = None
    description: Optional[str] = None


class OrderPublicSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    reseller_id: int
    status: OrderStatus
    description: Optional[str] = None
    order_items: List[OrderItemPublicSchema]
    created_at: datetime
    updated_at: datetime


class OrderListPublicSchema(BaseModel):
    orders: List[OrderPublicSchema]
    offset: int
    limit: int
