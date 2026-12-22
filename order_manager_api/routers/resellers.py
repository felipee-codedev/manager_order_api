from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import exists, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from order_manager_api.core.database import get_session
from order_manager_api.core.security import get_current_user
from order_manager_api.models import Order, Reseller, User
from order_manager_api.schemas.resellers import (
    ResellerListPublicSchema,
    ResellerPublicSchema,
    ResellerSchema,
    ResellerUpdateSchema,
)

router = APIRouter()


@router.post(
    path='/',
    response_model=ResellerPublicSchema,
    status_code=status.HTTP_201_CREATED,
)
async def create_reseller(
    reseller: ResellerSchema,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):

    name_exists = await session.scalar(
        select(exists().where(Reseller.name == reseller.name))
    )

    if name_exists:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail='Reseller Already exists',
        )

    cpf_exists = await session.scalar(
        select(exists().where(Reseller.cpf == reseller.cpf))
    )

    if cpf_exists:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail='CPF Already exists',
        )

    phone_exists = await session.scalar(
        select(exists().where(Reseller.phone == reseller.phone))
    )

    if phone_exists:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail='Phone Already exists',
        )

    email_exists = await session.scalar(
        select(exists().where(Reseller.email == reseller.email))
    )

    if email_exists:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail='Email Already exists',
        )

    new_reseller = Reseller(
        name=reseller.name,
        cpf=reseller.cpf,
        phone=reseller.phone,
        email=reseller.email,
        city=reseller.city,
        state=reseller.state,
        address=reseller.address,
        status=reseller.status,
        commission=reseller.commission,
    )

    session.add(new_reseller)
    await session.commit()
    await session.refresh(new_reseller)

    return new_reseller


@router.get(
    path='/',
    response_model=ResellerListPublicSchema,
    status_code=status.HTTP_200_OK,
)
async def list_resellers(
    offset: int = Query(0, ge=0),
    limit: int = Query(1, ge=1, le=10),
    search: Optional[str] = Query(
        None, description='Search term for filtering resellers by name or cpf'
    ),
    status_active: Optional[bool] = Query(
        None, description='Filter resellers active'
    ),
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):

    query = select(Reseller)

    if search:
        search_filter = f'%{search}%'
        query = query.where(
            (Reseller.name.ilike(search_filter))
            | (Reseller.email.ilike(search_filter))
        )

    if status_active is not None:
        query = query.where(Reseller.status == status_active)

    query = query.offset(offset).limit(limit)

    result = await session.execute(query)

    resellers = result.scalars().all()

    return {'resellers': resellers, 'offset': offset, 'limit': limit}


@router.put(
    path='/{reseller_id}',
    response_model=ResellerPublicSchema,
    status_code=status.HTTP_200_OK,
)
async def update_reseller(
    reseller_id: int,
    reseller_update: ResellerUpdateSchema,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):

    reseller = await session.get(Reseller, reseller_id)

    if not reseller:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail='Reseller not found'
        )

    reseller_data = reseller_update.model_dump(exclude_unset=True)

    if 'name' in reseller_data:
        name_exists = await session.scalar(
            select(
                exists()
                .where(Reseller.name == reseller_data['name'])
                .where(Reseller.id != reseller.id)
            )
        )

        if name_exists:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail='Name already exist',
            )

    if 'cpf' in reseller_data:
        cpf_exists = await session.scalar(
            select(
                exists()
                .where(Reseller.cpf == reseller_data['cpf'])
                .where(Reseller.id != reseller.id)
            )
        )

        if cpf_exists:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail='CPF already exist',
            )

    if 'phone' in reseller_data:
        phone_exists = await session.scalar(
            select(
                exists()
                .where(Reseller.phone == reseller_data['phone'])
                .where(Reseller.id != reseller.id)
            )
        )

        if phone_exists:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail='Phone already exist',
            )

    if 'email' in reseller_data:
        email_exists = await session.scalar(
            select(
                exists()
                .where(Reseller.email == reseller_data['email'])
                .where(Reseller.id != reseller.id)
            )
        )

        if email_exists:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail='Email already exist',
            )

    for key, value in reseller_data.items():
        setattr(reseller, key, value)

    session.add(reseller)
    await session.commit()
    await session.refresh(reseller)

    return reseller


@router.delete(path='/{reseller_id}', status_code=status.HTTP_204_NO_CONTENT)
async def delete_reseller(
    reseller_id: int,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):

    reseller = await session.get(Reseller, reseller_id)

    if not reseller:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail='Reseller not found'
        )

    reseller_count = await session.scalar(
        select(func.count())
        .select_from(Order)
        .where(Order.reseller_id == reseller_id)
    )

    if reseller_count > 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail='Cannot delete reseller with associated order',
        )

    await session.delete(reseller)
    await session.commit()
