from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, EmailStr

from order_manager_api.models.users import Role


class UserSchema(BaseModel):
    username: str
    email: EmailStr
    password: str
    role: Role


class UserUpdateSchema(BaseModel):
    username: Optional[str] = None
    email: Optional[EmailStr] = None
    password: Optional[str] = None
    role: Optional[Role] = None


class UserPublicSchema(BaseModel):
    id: int
    username: str
    email: EmailStr
    created_at: datetime
    update_at: datetime


class UserListPublicSchema(BaseModel):
    users: List[UserPublicSchema]
    offset: int
    limit: int
