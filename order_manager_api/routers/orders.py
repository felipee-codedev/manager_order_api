from typing import Annotated
from unittest import result

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from order_manager_api.core.database import get_session
from order_manager_api.models import Order, OrderItem, Production, Reseller
from order_manager_api.schemas.orders import OrderPublicSchema, OrderSchema, OrderItemPublicSchema, OrderItemSchema

router = APIRouter()


@router.post(
    path="/", response_model=OrderPublicSchema, status_code=status.HTTP_201_CREATED
)
async def create_order(order_data: OrderSchema, session: AsyncSession = Depends(get_session)):

    reseller = await session.get(Reseller, order_data.reseller_id)

    if not reseller:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Reseller with id {order_data.reseller_id} not found",
        )

    order = Order(
        reseller_id=order_data.reseller_id,
        status=order_data.status,
        description=order_data.description,
    )
    session.add(order)
    await session.commit()
    return order

@router.post("/{order_id}/items", response_model=OrderItemPublicSchema, status_code=status.HTTP_201_CREATED)
async def create_order_item(order_id: int, item_data: OrderItemSchema, session: AsyncSession = Depends(get_session)):

    order = await session.get(Order, order_id)
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Order with id {order_id} not found",
        )
    
    item = await session.get(Production, item_data.product_id)
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Product with id {item_data.product_id} not found",
        )

    