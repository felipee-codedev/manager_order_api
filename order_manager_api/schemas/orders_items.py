from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class OrderItemSchema(BaseModel):
    product_id: int
    amount: int = Field(gt=0)


class OrderItemUpdateSchema(BaseModel):
    amount: int = Field(gt=0)


class OrderItemPublicSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    product_id: int
    name_product: str
    amount: int
    price_unit: Decimal
