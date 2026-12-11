from contextlib import asynccontextmanager

from fastapi import FastAPI, status

from order_manager_api.core.database import engine
from order_manager_api.models import Base
from order_manager_api.routers import orders
from order_manager_api.routers import users
from order_manager_api.routers import resellers



app = FastAPI()

app.include_router(router= orders.router,prefix="/api/v1/orders",tags=["orders"])

app.include_router(router= users.router,prefix="/api/v1/users",tags=["users"])

app.include_router(router= resellers.router,prefix="/api/v1/resellers", tags=["resellers"])



"""INFRA"""
@app.get("/", status_code=status.HTTP_200_OK)
async def root():
    return {"message": "Welcome to the Order Manager API!"}
