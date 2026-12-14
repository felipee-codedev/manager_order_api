from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from order_manager_api.core.database import get_session
from order_manager_api.models import Order, OrderItem, Reseller, Product
from order_manager_api.schemas.orders import OrderPublicSchema, OrderSchema

router = APIRouter()

@router.post(
    path="/",
    response_model=OrderPublicSchema,
    status_code= status.HTTP_201_CREATED
)
async def create_order(order: OrderSchema, session: AsyncSession = Depends(get_session)):

    reseller = await session.get(Reseller, order.reseller_id)

    if not reseller:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Reseller not found")

    new_order = Order(
        reseller_id = order.reseller_id,
        status = order.status,
        description = order.description,
    )

    for item in order.order_items:
        product = await session.get(Product, item.product_id)

        if not product:
            raise HTTPException(status.HTTP_404_NOT_FOUND, f"Product {item.product_id} not found")

        if product.amount < item.amount:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, f"Insufficient stock for '{product.name_product}'")

        product.amount -= item.amount

        new_order.order_items.append(
            OrderItem(product_id=product.id, amount=item.amount, price_unit=product.price)
        )

    session.add(new_order)
    await session.commit()

    await session.refresh(new_order)
    await session.refresh(new_order, ["order_items"])

    return new_order
