from datetime import datetime
from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel, ConfigDict

from order_manager_api.models.products import ProductType


class ProductSchema(BaseModel):
    name_product: str
    type: ProductType
    code_product: str
    description: Optional[str] = None
    amount: int
    price: Decimal


class ProductUpdateSchema(BaseModel):
    name_product: Optional[str] = None
    type: Optional[ProductType] = None
    code_product: Optional[str] = None
    description: Optional[str] = None
    amount: Optional[int] = None
    price: Optional[Decimal] = None


class ProductPublicSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name_product: str
    type: ProductType
    code_product: str
    description: Optional[str] = None
    amount: int
    price: Decimal
    created_at: datetime
    updated_at: datetime


class ProductPublicListSchema(BaseModel):
    products: List[ProductPublicSchema]
    offset: int
    limit: int
