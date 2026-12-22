from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import exists, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from order_manager_api.core.database import get_session
from order_manager_api.core.security import get_current_user
from order_manager_api.models import Order, OrderItem, Product, User
from order_manager_api.schemas.orders import OrderPublicSchema
from order_manager_api.schemas.orders_items import (
    OrderItemSchema,
    OrderItemUpdateSchema,
)

router = APIRouter()


@router.post(
    path='/{order_id}/items',
    response_model=OrderPublicSchema,
    status_code=status.HTTP_201_CREATED,
)
async def add_order_item(
    order_id: int,
    item: OrderItemSchema,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):

    order = await session.get(Order, order_id)

    if not order:
        raise HTTPException(status.HTTP_404_NOT_FOUND, 'Order not found')

    product = await session.get(Product, item.product_id)

    if not product:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND,
            f'Product {item.product_id} not found',
        )

    item_already_in_order = await session.scalar(
        select(
            exists().where(
                OrderItem.order_id == order_id,
                OrderItem.product_id == item.product_id,
            )
        )
    )

    if item_already_in_order:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"Product '{product.name_product}' is already in this order",
        )

    if product.amount < item.amount:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            f"Insufficient stock for '{product.name_product}'",
        )

    product.amount -= item.amount

    new_order_item = OrderItem(
        order_id=order.id,
        product_id=product.id,
        name_product=product.name_product,
        amount=item.amount,
        price_unit=product.price,
    )

    session.add(new_order_item)

    await session.commit()
    await session.refresh(new_order_item)

    result = await session.execute(
        select(Order)
        .options(selectinload(Order.order_items))
        .where(Order.id == order_id)
    )

    order_with_relations = result.scalar_one()

    return order_with_relations


@router.patch(
    path='/{order_id}/items/{item_id}',
    response_model=OrderPublicSchema,
    status_code=status.HTTP_200_OK,
)
async def update_order_item(
    order_id: int,
    item_id: int,
    item_update: OrderItemUpdateSchema,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):

    order = await session.get(Order, order_id)

    if not order:
        raise HTTPException(status.HTTP_404_NOT_FOUND, 'Order not found')

    order_item = await session.get(OrderItem, item_id)

    if not order_item or order_item.order_id != order_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, 'Order item not found')

    product = await session.get(Product, order_item.product_id)

    if product.amount + order_item.amount < item_update.amount:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            f"Insufficient stock for '{product.name_product}'",
        )

    product.amount += order_item.amount - item_update.amount
    order_item.amount = item_update.amount

    await session.commit()
    await session.refresh(order)

    result = await session.execute(
        select(Order)
        .options(selectinload(Order.order_items))
        .where(Order.id == order_id)
    )

    order_with_relations = result.scalar_one()

    return order_with_relations


@router.delete(
    path='/{order_id}/items/{item_id}',
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_order_item(
    order_id: int,
    item_id: int,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):

    order = await session.get(Order, order_id)

    if not order:
        raise HTTPException(status.HTTP_404_NOT_FOUND, 'Order not found')

    order_item = await session.get(OrderItem, item_id)

    if not order_item or order_item.order_id != order_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, 'Order item not found')

    product = await session.get(Product, order_item.product_id)
    product.amount += order_item.amount

    await session.delete(order_item)
    await session.commit()
