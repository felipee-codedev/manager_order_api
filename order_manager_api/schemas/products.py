from pydantic import BaseModel, ConfigDict, Field
from datetime import datetime
from typing import Optional, List
from decimal import Decimal
from order_manager_api.models.products import ProductType

class ProductSchema(BaseModel):
    name_product: str
    type: ProductType
    code_product: str
    description: Optional[str] = None
    amount: int
    price: Decimal

class ProductUpdateSchema(BaseModel):
    name_product: Optional[str]
    type: Optional[ProductType]
    code_product: Optional[str]
    description: Optional[str] = None
    amount: Optional[int]
    price: Optional[Decimal]
    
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