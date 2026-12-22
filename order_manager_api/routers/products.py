from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import exists, select
from sqlalchemy.ext.asyncio import AsyncSession

from order_manager_api.core.database import get_session
from order_manager_api.core.security import get_current_user
from order_manager_api.models import Product, User
from order_manager_api.schemas.products import (
    ProductPublicListSchema,
    ProductPublicSchema,
    ProductSchema,
    ProductUpdateSchema,
)

router = APIRouter()


@router.post(
    path='/',
    response_model=ProductPublicSchema,
    status_code=status.HTTP_201_CREATED,
)
async def create_product(
    product: ProductSchema,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):

    code_product_exists = await session.scalar(
        select(exists().where(Product.code_product == product.code_product))
    )

    if code_product_exists:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail='Product code already exists',
        )

    name_product_exist = await session.scalar(
        select(exists().where(Product.name_product == product.name_product))
    )

    if name_product_exist:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail='Name product already exists',
        )

    new_product = Product(
        name_product=product.name_product,
        type=product.type,
        code_product=product.code_product,
        description=product.description,
        amount=product.amount,
        price=product.price,
    )

    session.add(new_product)
    await session.commit()
    await session.refresh(new_product)

    return new_product


@router.get(
    path='/',
    response_model=ProductPublicListSchema,
    status_code=status.HTTP_200_OK,
)
async def list_products(
    search: Optional[str] = Query(None, description=''),
    offset: int = Query(0, ge=0, description=''),
    limit: int = Query(10, ge=1, le=10),
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):

    query = select(Product)

    if search:
        search_filter = f'%{search}%'
        query = query.where(
            Product.name_product.ilike(search_filter)
            | Product.code_product.ilike(search_filter)
        )

    query = query.offset(offset).limit(limit)

    result = await session.execute(query)

    products = result.scalars().all()

    return {'products': products, 'offset': offset, 'limit': limit}


@router.put(
    path='/{product_id}',
    response_model=ProductPublicSchema,
    status_code=status.HTTP_200_OK,
)
async def update_product(
    product_id: int,
    product_update: ProductUpdateSchema,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):

    product = await session.get(Product, product_id)

    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail='Product not found'
        )

    product_data = product_update.model_dump(exclude_unset=True)

    if 'name_product' in product_data:
        name_product_exists = await session.scalar(
            select(
                exists()
                .where(Product.name_product == product_data['name_product'])
                .where(Product.id != product_id)
            )
        )

        if name_product_exists:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail='Name product already exists',
            )

    if 'code_product' in product_data:
        code_product_exists = await session.scalar(
            select(
                exists()
                .where(Product.code_product == product_data['code_product'])
                .where(Product.id != product_id)
            )
        )

        if code_product_exists:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail='Code product already exists',
            )

    for key, value in product_data.items():
        setattr(product, key, value)

    session.add(product)
    await session.commit()
    await session.refresh(product)

    return product


@router.delete(path='/{product_id}', status_code=status.HTTP_204_NO_CONTENT)
async def delete_product(
    product_id: int,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):

    product = await session.get(Product, product_id)

    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail='Product not found'
        )

    await session.delete(product)
    await session.commit()
