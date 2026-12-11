from pydantic import BaseModel, ConfigDict, Field,EmailStr
from datetime import datetime
from typing import Optional, List
from order_manager_api.models.resellers import ResellerCity, ResellerState, ResellerCommission



class ResellerSchema(BaseModel):
    name: str
    cpf: str
    phone: str
    email: EmailStr
    city: ResellerCity
    state: ResellerState
    address: Optional[str] = None
    status: bool
    commission: ResellerCommission


class ResellerUpdateSchema(BaseModel):
    name: Optional[str]
    cpf: Optional[str]
    phone: Optional[str]
    email: Optional[EmailStr]
    city: Optional[ResellerCity]
    state: Optional[ResellerState]
    address: Optional[str] = None
    status: Optional[bool]
    commission: Optional[ResellerCommission]

class ResellerPublicSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    cpf: str
    phone: str
    email: EmailStr
    city: ResellerCity
    state: ResellerState
    address: Optional[str] = None
    status: bool
    created_at: datetime
    updated_at: datetime

class ResellerListPublicSchema(BaseModel):
    resellers: List[ResellerPublicSchema]
    offset: int 
    limit: int