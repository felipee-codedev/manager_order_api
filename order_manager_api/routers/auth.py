from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from order_manager_api.core.database import get_session
from order_manager_api.core.security import (
    authenticate_user,
    create_access_token,
    get_current_user,
)
from order_manager_api.models.users import User
from order_manager_api.schemas.auth import LoginRequestSchema
from order_manager_api.schemas.users import UserPublicSchema

router = APIRouter()


@router.post(
    path='/token',
    status_code=status.HTTP_200_OK,
    summary='Authenticate user and return access token',
)
async def token(
    login_data: LoginRequestSchema,
    response: Response,
    db: AsyncSession = Depends(get_session),
):
    user = await authenticate_user(login_data.email, login_data.password, db)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail='Invalid email or password',
            headers={'WWW-Authenticate': 'Bearer'},
        )

    access_token = create_access_token(data={'sub': str(user.id)})

    response.set_cookie(
        key='access_token',
        value=access_token,
        httponly=True,  # o JavaScript não consegue ler
        secure=False,  # True em produção (HTTPS)
        samesite='lax',
        max_age=30 * 60,
        path='/api',
    )

    return {'message': 'Logged in'}


@router.post(path='/logout', status_code=status.HTTP_200_OK)
async def logout(response: Response):
    response.delete_cookie(key='access_token', path='/api')
    return {'message': 'Logged out'}


@router.post(
    path='/refresh_token',
    status_code=status.HTTP_200_OK,
    summary='Refresh access token',
)
async def refresh_token(
    response: Response, current_user: User = Depends(get_current_user)
):
    access_token = create_access_token(data={'sub': str(current_user.id)})

    response.set_cookie(
        key='access_token',
        value=access_token,
        httponly=True,  # o JavaScript não consegue ler
        secure=False,  # True em produção (HTTPS)
        samesite='lax',
        max_age=30 * 60,
        path='/api',
    )

    return {'message': 'Token refreshed'}

@router.get(
    path='/me',
    response_model=UserPublicSchema,
)
async def me(current_user: User = Depends(get_current_user)):
    return current_user