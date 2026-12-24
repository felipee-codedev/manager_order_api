from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import exists, select
from sqlalchemy.ext.asyncio import AsyncSession

from order_manager_api.core.database import get_session
from order_manager_api.core.security import (
    get_current_user,
    hash_password,
    verify_user_ownership,
)
from order_manager_api.models import User
from order_manager_api.schemas.users import (
    UserListPublicSchema,
    UserPublicSchema,
    UserSchema,
    UserUpdateSchema,
)

router = APIRouter()


@router.post(
    path='/',
    response_model=UserPublicSchema,
    status_code=status.HTTP_201_CREATED,
)
async def create_user(
    user: UserSchema, session: AsyncSession = Depends(get_session), current_user: User = Depends(get_current_user)
):

    if current_user.role != 'admin':
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail='Only administrators can perform this action',
        )

    email_exists = await session.scalar(
        select(exists().where(User.email == user.email))
    )

    if email_exists:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail='Email already exists',
        )

    username_exists = await session.scalar(
        select(exists().where(User.username == user.username))
    )

    if username_exists:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail='Username already exists',
        )

    new_user = User(
        username=user.username,
        password=hash_password(user.password),
        email=user.email,
        role=user.role
    )

    session.add(new_user)
    await session.commit()
    await session.refresh(new_user)
    return new_user


@router.get(
    path='/',
    response_model=UserListPublicSchema,
    status_code=status.HTTP_200_OK,
)
async def list_users(
    offset: int = Query(0, ge=0, description='Offset for pagination'),
    limit: int = Query(10, ge=1, le=10),
    search: Optional[str] = Query(
        None,
        description='Search term for filtering users by username or email',
    ),
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):

    query = select(User)

    if search:
        search_filter = f'%{search}%'
        query = query.where(
            (User.username.like(search_filter))
            | (User.email.like(search_filter))
        )

    query = query.offset(offset).limit(limit)

    result = await session.execute(query)
    users = result.scalars().all()

    return {'users': users, 'offset': offset, 'limit': limit}


@router.put(
    path='/{user_id}',
    response_model=UserPublicSchema,
    status_code=status.HTTP_200_OK,
)
async def update_user(
    user_id: int,
    user_update: UserUpdateSchema,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    if current_user.role != 'admin':
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail='Only administrators can perform this action',
        )

    user = await session.get(User, user_id)

    if not user: 
        raise HTTPException(
            status_code= status.HTTP_404_NOT_FOUND,
            detail= "User not found"
        )

    user_data = user_update.model_dump(exclude_unset=True)

    if 'username' in user_data:
        username_exists = await session.scalar(
            select(
                exists()
                .where(User.username == user_data['username'])
                .where(User.id != user_id)
            )
        )
        if username_exists:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail='Username already exists',
            )

    if 'email' in user_data:
        email_exists = await session.scalar(
            select(
                exists()
                .where(User.email == user_data['email'])
                .where(User.id != user_id)
            )
        )
        if email_exists:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail='Email already exists',
            )

    if 'password' in user_data:
        user_data['password'] = hash_password(user_data['password'])

    for key, value in user_data.items():
        setattr(user, key, value)

    await session.commit()
    await session.refresh(user)
    return user


@router.delete(path='/{user_id}', status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(
    user_id: int,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    
    if current_user.role != 'admin':
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail='Only administrators can perform this action',
        )

    user = await session.get(User, user_id)

    if not user: 
        raise HTTPException(
            status_code= status.HTTP_404_NOT_FOUND,
            detail= "User not found"
        )

    await session.delete(user)
    await session.commit()
