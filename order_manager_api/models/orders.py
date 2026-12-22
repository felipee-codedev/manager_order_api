from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import ForeignKey, Integer, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from order_manager_api.models import Base

if TYPE_CHECKING:
    from order_manager_api.models import Reseller


class OrderStatus(str, Enum):
    PENDING = 'pending'
    PROCESSING = 'processing'
    COMPLETED = 'completed'
    CANCELLED = 'cancelled'


class Order(Base):
    __tablename__ = 'orders'

    id: Mapped[int] = mapped_column(primary_key=True)
    reseller_id: Mapped[int] = mapped_column(ForeignKey('resellers.id'))
    status: Mapped[OrderStatus] = mapped_column(
        String(50), default=OrderStatus.PENDING
    )
    description: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        server_default=func.now(), onupdate=func.now()
    )

    reseller: Mapped['Reseller'] = relationship(
        'Reseller', back_populates='orders'
    )
    order_items: Mapped[List['OrderItem']] = relationship(
        'OrderItem', back_populates='order', cascade='all, delete-orphan'
    )


class OrderItem(Base):
    __tablename__ = 'order_items'

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey('orders.id'))
    product_id: Mapped[int] = mapped_column(ForeignKey('products.id'))
    name_product: Mapped[str] = mapped_column(String(50))
    amount: Mapped[int] = mapped_column(Integer)
    price_unit: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        server_default=func.now(), onupdate=func.now()
    )

    order: Mapped['Order'] = relationship(
        'Order', back_populates='order_items'
    )
