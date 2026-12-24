import os

# Precisa vir antes dos imports da aplicação: o engine e as Settings são
# criados no import. Assim os testes não dependem do .env nem do order.db.
os.environ['DATABASE_URL'] = 'sqlite+aiosqlite:///:memory:'
os.environ['JWT_SECRET_KEY'] = 'test-secret-key-with-at-least-32-bytes'
os.environ['JWT_ALGORITHM'] = 'HS256'
os.environ['JWT_EXPIRATION_MINUTES'] = '30'

from decimal import Decimal  # noqa: E402

import pytest  # noqa: E402
import pytest_asyncio  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy.ext.asyncio import (  # noqa: E402
    AsyncSession,
    create_async_engine,
)

from order_manager_api.app import app  # noqa: E402
from order_manager_api.core.database import get_session  # noqa: E402
from order_manager_api.core.security import (  # noqa: E402
    create_access_token,
    hash_password,
)
from order_manager_api.models import (  # noqa: E402
    Base,
    Order,
    OrderItem,
    Product,
    Reseller,
    User,
)
from order_manager_api.models.orders import OrderStatus  # noqa: E402
from order_manager_api.models.products import ProductType  # noqa: E402
from order_manager_api.models.resellers import (  # noqa: E402
    ResellerCity,
    ResellerCommission,
    ResellerState,
)
from order_manager_api.models.users import Role  # noqa: E402


@pytest_asyncio.fixture
async def session():
    engine = create_async_engine(
        url='sqlite+aiosqlite:///:memory:',
    )

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with AsyncSession(engine, expire_on_commit=False) as session:
        yield session

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

    await engine.dispose()


@pytest.fixture
def client(session):
    def get_session_override():
        # Em produção cada request tem sua própria session. Limpar o cache
        # de objetos evita que um request enxergue dados do anterior.
        session.expunge_all()
        return session

    with TestClient(app) as client:
        app.dependency_overrides[get_session] = get_session_override
        yield client

    app.dependency_overrides.clear()


async def save(session, instance):
    session.add(instance)
    await session.commit()
    await session.refresh(instance)
    return instance


# --- users / auth ---


@pytest.fixture
def user_password():
    return 'secret123'


@pytest.fixture
def user_data():
    return {
        'username': 'newuser',
        'email': 'newuser@example.com',
        'password': 'newpass123',
        'role': 'user',
    }


@pytest_asyncio.fixture
async def user(session, user_password):
    return await save(
        session,
        User(
            username='alice',
            email='alice@example.com',
            password=hash_password(user_password),
        ),
    )


@pytest_asyncio.fixture
async def other_user(session, user_password):
    return await save(
        session,
        User(
            username='bob',
            email='bob@example.com',
            password=hash_password(user_password),
        ),
    )


@pytest_asyncio.fixture
async def admin(session, user_password):
    return await save(
        session,
        User(
            username='admin',
            email='admin@example.com',
            password=hash_password(user_password),
            role=Role.ADM,
        ),
    )


@pytest.fixture
def token(user):
    return create_access_token({'sub': str(user.id)})


@pytest.fixture
def auth_headers(token):
    return {'Authorization': f'Bearer {token}'}


@pytest.fixture
def auth_client(client, auth_headers):
    """Client autenticado como 'user' (alice)."""
    client.headers.update(auth_headers)
    return client


@pytest.fixture
def admin_headers(admin):
    token = create_access_token({'sub': str(admin.id)})
    return {'Authorization': f'Bearer {token}'}


@pytest.fixture
def admin_client(client, admin_headers):
    """Client autenticado como 'admin'. Não use junto com 'auth_client'."""
    client.headers.update(admin_headers)
    return client


# --- resellers ---


@pytest.fixture
def reseller_data():
    return {
        'name': 'Carla Souza',
        'cpf': '333.333.333-33',
        'phone': '11933333333',
        'email': 'carla@example.com',
        'city': 'São Paulo',
        'state': 'SP',
        'address': 'Rua C, 3',
        'status': True,
        'commission': '30%',
    }


@pytest_asyncio.fixture
async def reseller(session):
    return await save(
        session,
        Reseller(
            name='Ana Silva',
            cpf='111.111.111-11',
            phone='11911111111',
            email='ana@example.com',
            city=ResellerCity.SAO_PAULO,
            state=ResellerState.SAO_PAULO,
            address='Rua A, 1',
            status=True,
            commission=ResellerCommission.PERCENT_30,
        ),
    )


@pytest_asyncio.fixture
async def other_reseller(session):
    """Revendedor inativo."""
    return await save(
        session,
        Reseller(
            name='Bruno Lima',
            cpf='222.222.222-22',
            phone='21922222222',
            email='bruno@example.com',
            city=ResellerCity.RIO_DE_JANEIRO,
            state=ResellerState.RIO_DE_JANEIRO,
            address='Rua B, 2',
            status=False,
            commission=ResellerCommission.PERCENT_40,
        ),
    )


# --- products ---


@pytest.fixture
def product_data():
    return {
        'name_product': 'Pulseira',
        'type': 'prata',
        'code_product': 'PUL-001',
        'description': 'Pulseira de prata',
        'amount': 5,
        'price': '49.90',
    }


@pytest_asyncio.fixture
async def product(session):
    return await save(
        session,
        Product(
            name_product='Anel',
            type=ProductType.TYPE_SILVER,
            code_product='ANL-001',
            description='Anel de prata',
            amount=10,
            price=Decimal('99.90'),
        ),
    )


@pytest_asyncio.fixture
async def other_product(session):
    return await save(
        session,
        Product(
            name_product='Colar',
            type=ProductType.TYPE_GOLD,
            code_product='COL-001',
            description=None,
            amount=3,
            price=Decimal('150.00'),
        ),
    )


# --- orders ---


@pytest_asyncio.fixture
async def order(session, reseller):
    return await save(
        session,
        Order(
            reseller_id=reseller.id,
            status=OrderStatus.EM_SEPARACAO,
            description='Primeiro pedido',
        ),
    )


@pytest_asyncio.fixture
async def other_order(session, reseller):
    return await save(
        session,
        Order(
            reseller_id=reseller.id,
            status=OrderStatus.ENTREGUE,
            description='Segundo pedido',
        ),
    )


@pytest_asyncio.fixture
async def order_item(session, order, product):
    """Item com 2 unidades; restam 10 no estoque do produto."""
    return await save(
        session,
        OrderItem(
            order_id=order.id,
            product_id=product.id,
            name_product=product.name_product,
            amount=2,
            price_unit=product.price,
        ),
    )
