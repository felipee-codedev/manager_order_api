from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import exists, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from order_manager_api.core.database import get_session
from order_manager_api.models import Order, OrderItem, Product, Reseller
from order_manager_api.schemas.orders import (
    OrderListPublicSchema,
    OrderPublicSchema,
    OrderSchema,
    OrderUpdateSchema,
)

router = APIRouter()


@router.post(
    path='/',
    response_model=OrderPublicSchema,
    status_code=status.HTTP_201_CREATED,
)
async def create_order(
    order: OrderSchema, session: AsyncSession = Depends(get_session)
):

    reseller = await session.get(Reseller, order.reseller_id)

    if not reseller:
        raise HTTPException(status.HTTP_404_NOT_FOUND, 'Reseller not found')

    new_order = Order(
        reseller_id=order.reseller_id,
        status=order.status,
        description=order.description,
    )

    for item in order.order_items:
        product = await session.get(Product, item.product_id)

        if not product:
            raise HTTPException(
                status.HTTP_404_NOT_FOUND,
                f'Product {item.product_id} not found',
            )

        if product.amount < item.amount:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST,
                f"Insufficient stock for '{product.name_product}'",
            )

        product.amount -= item.amount

        new_order.order_items.append(
            OrderItem(
                product_id=product.id,
                amount=item.amount,
                price_unit=product.price,
            )
        )

    session.add(new_order)
    await session.commit()
    await session.refresh(new_order)

    result = await session.execute(
        select(Order)
        .options(selectinload(Order.order_items))
        .where(Order.id == new_order.id)
    )

    order_with_relations = result.scalar_one()

    return order_with_relations


@router.get(
    path='/',
    response_model=OrderListPublicSchema,
    status_code=status.HTTP_200_OK,
)
async def list_orders(
    search: Optional[str] = Query(None, description=''),
    offset: int = Query(0, ge=0, description=''),
    limit: int = Query(10, ge=1, le=100),
    session: AsyncSession = Depends(get_session),
):

    query = select(Order).options(selectinload(Order.order_items))

    if search:
        search_filter = f'%{search}%'
        query = query.where(Order.status.ilike(search_filter))

    query.offset(offset).limit(limit)

    result = await session.execute(query)
    orders = result.scalars().all()

    return {'orders': orders, 'offset': offset, 'limit': limit}


@router.put(
    path='/{order_id}',
    response_model=OrderPublicSchema,
    status_code=status.HTTP_201_CREATED,
)
async def update_order(
    order_id: int,
    order_update: OrderUpdateSchema,
    session: AsyncSession = Depends(get_session),
):

    order = await session.get(Order, order_id)

    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail='Order not found'
        )

    order_data = order_update.model_dump(exclude_unset=True)

    if 'product_id' in order_data['order_items']['product_id']:
        product_exists = await session.scalar(
            select(
                exists().where(
                    Product.id == order_data['order_items']['product_id']
                )
            )
        )

        if not product_exists:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail='Product not found',
            )

    if 'amount' in order_data['order_items']['amount']:
        amount = await session.scalar(
            select(Product).where(
                order_data['order_items']['amount'] > Product.amount
            )
        )

        if amount:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail='Insufficient stock',
            )

    for key, value in order_data.items():
        setattr(order, key, value)

    await session.commit()
    await session.refresh(order)

    result = await session.execute(
        select(Order)
        .options(selectinload(Order.order_items))
        .where(Order.id == order_id)
    )

    order_with_relations = result.scalar_one()

    return order_with_relations


@router.delete(path='/{order_id}', status_code=status.HTTP_204_NO_CONTENT)
async def delete_order(
    order_id: int, session: AsyncSession = Depends(get_session)
):

    order = await session.get(Order, order_id)

    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail='Order not found'
        )

    await session.delete(order)
    await session.commit()
