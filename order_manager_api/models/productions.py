from sqlalchemy import ForeignKey, Integer, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from enum import Enum
from typing import TYPE_CHECKING, List, Optional
from datetime import datetime
from decimal import Decimal

from order_manager_api.models import Base

class ProductionType(str, Enum):
    TYPE_SILVER = "prata"
    TYPE_GOLD = "banhado a ouro"

class Production(Base):
    __tablename__ = "productions"

    id: Mapped[int] = mapped_column(primary_key=True)
    name_product: Mapped[str] = mapped_column(String(100))
    type: Mapped[ProductionType] = mapped_column(String(50))
    code_product: Mapped[str] = mapped_column(String(50))
    description: Mapped[Optional[str]] = mapped_column(Text)
    amount: Mapped[int] = mapped_column(Integer)
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    created_at: Mapped[datetime] = mapped_column(
        server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        server_default=func.now(), onupdate=func.now()
    )