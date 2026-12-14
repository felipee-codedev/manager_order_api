from contextlib import asynccontextmanager

from fastapi import FastAPI, status

from order_manager_api.core.database import engine
from order_manager_api.models import Base
from order_manager_api.routers import orders
from order_manager_api.routers import users
from order_manager_api.routers import resellers
from order_manager_api.routers import products


app = FastAPI()

app.include_router(router= orders.router,prefix="/api/v1/orders",tags=["orders"])

app.include_router(router= users.router,prefix="/api/v1/users",tags=["users"])

app.include_router(router= resellers.router,prefix="/api/v1/resellers", tags=["resellers"])

app.include_router(router= products.router,prefix="/api/v1/products", tags=["products"])

"""INFRA"""
@app.get("/", status_code=status.HTTP_200_OK)
async def root():
    return {"message": "Welcome to the Order Manager API!"}
