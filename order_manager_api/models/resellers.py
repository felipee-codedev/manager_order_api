from sqlalchemy import ForeignKey, Integer, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from enum import Enum
from typing import TYPE_CHECKING, List, Optional
from datetime import datetime
from decimal import Decimal


from order_manager_api.models import Base

if TYPE_CHECKING:
    from order_manager_api.models import Order

class ResellerCity(str, Enum):
    SAO_PAULO = "São Paulo"
    RIO_DE_JANEIRO = "Rio de Janeiro"
    BELO_HORIZONTE = "Belo Horizonte"
    PORTO_ALEGRE = "Porto Alegre"
    CURITIBA = "Curitiba"
    SALVADOR = "Salvador"
    FORTALEZA = "Fortaleza"
    BRASILIA = "Brasília"
    RECIFE = "Recife"
    MANAUS = "Manaus"

class ResellerState(str, Enum):
    SAO_PAULO = "SP"
    RIO_DE_JANEIRO = "RJ"
    MINAS_GERAIS = "MG"
    RIO_GRANDE_DO_SUL = "RS"
    PARANA = "PR"
    BAHIA = "BA"
    CEARA = "CE"
    DISTRITO_FEDERAL = "DF"
    PERNAMBUCO = "PE"
    AMAZONAS = "AM"

class ResellerCommission(str, Enum):
    PERCENT_30 = "30%"
    PERCENT_40 = "40%"

class Reseller(Base):
    __tablename__ = "resellers"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    cpf: Mapped[str] = mapped_column(String(14), unique=True)
    phone: Mapped[Optional[str]] = mapped_column(String(20), unique=True)
    email: Mapped[str] = mapped_column(String(100), unique=True)
    city: Mapped[ResellerCity] = mapped_column(String(100))
    state: Mapped[ResellerState] = mapped_column(String(100))
    address: Mapped[Optional[str]] = mapped_column(Text)
    status: Mapped[bool] = mapped_column(default=True)
    commission: Mapped[ResellerCommission] = mapped_column(String(10))
    created_at: Mapped[datetime] = mapped_column(
        server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        server_default=func.now(), onupdate=func.now()
    )

    orders: Mapped[List["Order"]] = relationship("Order", back_populates="reseller")