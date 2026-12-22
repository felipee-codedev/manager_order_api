from fastapi import FastAPI, status

from order_manager_api.routers import (
    auth,
    orders,
    orders_items,
    products,
    resellers,
    users,
)

app = FastAPI(title='Order Manager API', version='0.1.0')


app.include_router(
    router=orders.router, prefix='/api/v1/orders', tags=['orders']
)

app.include_router(
    router=orders_items.router, prefix='/api/v1/orders', tags=['orders items']
)

app.include_router(router=users.router, prefix='/api/v1/users', tags=['users'])

app.include_router(router=auth.router, prefix='/api/v1/auth', tags=['auth'])

app.include_router(
    router=resellers.router, prefix='/api/v1/resellers', tags=['resellers']
)

app.include_router(
    router=products.router, prefix='/api/v1/products', tags=['products']
)

"""INFRA"""


@app.get('/', status_code=status.HTTP_200_OK)
async def root():
    return {'message': 'Welcome to the Order Manager API!'}
