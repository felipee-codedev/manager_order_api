from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime
from typing import Optional, List
from decimal import Decimal
from order_manager_api.models.orders import OrderStatus


class OrderItemSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    product_id: int
    amount: int = Field(gt=0, description="The amount of the product in the order item")
    price_unit: Decimal = Field(gt=0, description="The unit price of the product in the order item")

class OrderItemPublicSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    product_id: int
    amount: int = Field(gt=0, description="The amount of the product in the order item")
    price_unit: Decimal = Field(gt=0, description="The unit price of the product in the order item")
    created_at: datetime
    updated_at: datetime

class OrderSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    reseller_id: int 
    status: OrderStatus
    description: Optional[str] = None
    order_items: List[OrderItemSchema]

class OrderUpdateSchema(BaseModel):
    status: OrderStatus
    description: Optional[str] = None

class OrderPublicSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    reseller_id: int
    status: OrderStatus
    description: Optional[str] = None
    created_at: datetime
    updated_at: datetime



