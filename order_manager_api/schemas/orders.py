from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime
from typing import Optional, List
from decimal import Decimal
from order_manager_api.models.orders import OrderStatus


class OrderItemSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    product_id: int
    amount: int = Field(gt=0)
    price_unit: Decimal 
class OrderSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    reseller_id: int 
    status: OrderStatus
    description: Optional[str] = None
    order_items: List[OrderItemSchema] = Field(min_length=1)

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

