from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, exists
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from order_manager_api.core.database import get_session
from order_manager_api.models import Order, OrderItem, Reseller, Product
from order_manager_api.schemas.orders import OrderPublicSchema, OrderSchema, OrderItemPublicSchema, OrderItemSchema
router = APIRouter()




    