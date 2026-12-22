from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, EmailStr

from order_manager_api.models.resellers import (
    ResellerCity,
    ResellerCommission,
    ResellerState,
)


class ResellerSchema(BaseModel):
    name: str
    cpf: str
    phone: str
    email: EmailStr
    city: ResellerCity
    state: ResellerState
    address: str
    status: bool
    commission: ResellerCommission


class ResellerUpdateSchema(BaseModel):
    name: Optional[str] = None
    cpf: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[EmailStr] = None
    city: Optional[ResellerCity] = None
    state: Optional[ResellerState] = None
    address: Optional[str] = None
    status: Optional[bool] = None
    commission: Optional[ResellerCommission] = None


class ResellerPublicSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    cpf: str
    phone: str
    email: EmailStr
    city: ResellerCity
    state: ResellerState
    address: str
    status: bool
    created_at: datetime
    updated_at: datetime


class ResellerListPublicSchema(BaseModel):
    resellers: List[ResellerPublicSchema]
    offset: int
    limit: int
