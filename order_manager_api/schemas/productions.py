from pydantic import BaseModel, ConfigDict, Field
from datetime import datetime
from typing import Optional, List
from decimal import Decimal
from order_manager_api.models.productions import ProductionType

class ProductionSchema(BaseModel):
    name_product: str
    type: ProductionType
    code_product: str
    description: Optional[str] = None
    amount: int
    price: Decimal

class ProductionUpdateSchema(BaseModel):
    name_product: Optional[str]
    type: Optional[ProductionType]
    code_product: Optional[str]
    description: Optional[str] = None
    amount: Optional[int]
    price: Optional[Decimal]
    
class ProductionPublicSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name_product: str
    type: ProductionType
    code_product: str
    description: Optional[str] = None
    amount: int
    price: Decimal
    created_at: datetime
    updated_at: datetime