from datetime import datetime
from typing import TYPE_CHECKING, List

from sqlalchemy import func  # -> função de banco de dados
from sqlalchemy.orm import Mapped, mapped_column, relationship

from order_manager_api.models import Base



class User(Base):
    __tablename__ = 'users'

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(unique=True)
    password: Mapped[str]
    email: Mapped[str] = mapped_column(unique=True)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    update_at: Mapped[datetime] = mapped_column(
        onupdate=func.now(), server_default=func.now()
    )
   
