from decimal import Decimal

import pytest
from sqlalchemy import func, inspect, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from order_manager_api.core.database import get_session
from order_manager_api.models import (
    Order,
    OrderItem,
    Product,
    Reseller,
    User,
)
from order_manager_api.models.orders import OrderStatus


@pytest.mark.asyncio
async def test_connection(session):
    assert await session.scalar(text('SELECT 1')) == 1


@pytest.mark.asyncio
async def test_database_is_in_memory(session):
    assert session.bind.dialect.name == 'sqlite'
    assert session.bind.url.database == ':memory:'


@pytest.mark.asyncio
async def test_all_tables_are_created(session):
    connection = await session.connection()
    tables = await connection.run_sync(
        lambda conn: set(inspect(conn).get_table_names())
    )

    assert tables == {
        'users',
        'resellers',
        'products',
        'orders',
        'order_items',
    }


@pytest.mark.asyncio
async def test_get_session_yields_async_session():
    generator = get_session()
    db = await anext(generator)

    assert isinstance(db, AsyncSession)
    assert await db.scalar(text('SELECT 1')) == 1

    await generator.aclose()


@pytest.mark.asyncio
async def test_user_is_persisted_with_timestamps(session, user):
    session.expunge_all()
    saved = await session.scalar(select(User).where(User.id == user.id))

    assert saved is not user
    assert saved.username == 'alice'
    assert saved.email == 'alice@example.com'
    assert saved.created_at is not None
    assert saved.update_at is not None


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ('username', 'email'),
    [('alice', 'new@example.com'), ('new', 'alice@example.com')],
)
async def test_user_unique_constraints(session, user, username, email):
    session.add(User(username=username, email=email, password='x'))

    with pytest.raises(IntegrityError, match='UNIQUE'):
        await session.commit()


@pytest.mark.asyncio
async def test_user_required_column(session):
    session.add(User(username='alice', email='alice@example.com'))

    with pytest.raises(IntegrityError, match='NOT NULL'):
        await session.commit()


@pytest.mark.asyncio
async def test_rollback_discards_changes(session):
    session.add(User(username='temp', email='temp@example.com', password='x'))
    await session.flush()
    await session.rollback()

    assert await session.scalar(select(func.count()).select_from(User)) == 0


@pytest.mark.asyncio
async def test_reseller_unique_cpf(session, reseller):
    session.add(
        Reseller(
            name='Outro',
            cpf=reseller.cpf,
            phone='000',
            email='outro@example.com',
            city='Recife',
            state='PE',
            address='Rua X',
            commission='30%',
        )
    )

    with pytest.raises(IntegrityError, match='resellers.cpf'):
        await session.commit()


@pytest.mark.asyncio
async def test_product_unique_code(session, product):
    session.add(
        Product(
            name_product='Outro',
            type='prata',
            code_product=product.code_product,
            amount=1,
            price=Decimal('1.00'),
        )
    )

    with pytest.raises(IntegrityError, match='products.code_product'):
        await session.commit()


@pytest.mark.asyncio
async def test_product_price_keeps_decimal_precision(session, product):
    price = await session.scalar(
        select(Product.price).where(Product.id == product.id)
    )

    assert price == Decimal('99.90')


@pytest.mark.asyncio
async def test_order_default_status(session, reseller):
    order = Order(reseller_id=reseller.id)
    session.add(order)
    await session.commit()

    status = await session.scalar(
        select(Order.status).where(Order.id == order.id)
    )

    assert status == OrderStatus.EM_SEPARACAO


@pytest.mark.asyncio
async def test_order_relationships(session, order, order_item, reseller):
    await session.refresh(order, ['reseller', 'order_items'])

    assert order.reseller.id == reseller.id
    assert [item.id for item in order.order_items] == [order_item.id]


@pytest.mark.asyncio
async def test_deleting_order_cascades_to_items(session, order, order_item):
    await session.delete(order)
    await session.commit()

    count = await session.scalar(select(func.count()).select_from(OrderItem))

    assert count == 0
