from decimal import Decimal
from http import HTTPStatus

import pytest
import pytest_asyncio
from sqlalchemy import func, select

from order_manager_api.models import OrderItem, Product


def items_url(order_id, item_id=None):
    url = f'/api/v1/orders/{order_id}/items'
    return url if item_id is None else f'{url}/{item_id}'


@pytest_asyncio.fixture
async def get_stock(session):
    """Lê o estoque direto do banco, sem passar pelo cache da session."""

    async def _get_stock(product_id):
        return await session.scalar(
            select(Product.amount).where(Product.id == product_id)
        )

    return _get_stock


# --- POST ---


@pytest.mark.asyncio
async def test_add_item(auth_client, order, product, get_stock):
    response = auth_client.post(
        items_url(order.id), json={'product_id': product.id, 'amount': 4}
    )

    assert response.status_code == HTTPStatus.CREATED
    data = response.json()
    assert data['id'] == order.id
    (item,) = data['order_items']
    assert item['product_id'] == product.id
    assert item['name_product'] == 'Anel'
    assert item['amount'] == 4
    assert Decimal(item['price_unit']) == Decimal('99.90')
    assert await get_stock(product.id) == 6


def test_add_different_products(auth_client, order, product, other_product):
    for product_id in (product.id, other_product.id):
        response = auth_client.post(
            items_url(order.id), json={'product_id': product_id, 'amount': 1}
        )
        assert response.status_code == HTTPStatus.CREATED

    names = [i['name_product'] for i in response.json()['order_items']]
    assert names == ['Anel', 'Colar']


@pytest.mark.asyncio
async def test_add_item_with_entire_stock(
    auth_client, order, product, get_stock
):
    response = auth_client.post(
        items_url(order.id), json={'product_id': product.id, 'amount': 10}
    )

    assert response.status_code == HTTPStatus.CREATED
    assert await get_stock(product.id) == 0


@pytest.mark.asyncio
async def test_add_item_insufficient_stock(
    auth_client, order, product, get_stock
):
    response = auth_client.post(
        items_url(order.id), json={'product_id': product.id, 'amount': 11}
    )

    assert response.status_code == HTTPStatus.BAD_REQUEST
    assert response.json() == {'detail': "Insufficient stock for 'Anel'"}
    assert await get_stock(product.id) == 10


@pytest.mark.asyncio
async def test_add_item_already_in_order(
    auth_client, order, product, order_item, get_stock
):
    response = auth_client.post(
        items_url(order.id), json={'product_id': product.id, 'amount': 1}
    )

    assert response.status_code == HTTPStatus.CONFLICT
    assert response.json() == {
        'detail': "Product 'Anel' is already in this order"
    }
    assert await get_stock(product.id) == 10


def test_add_item_order_not_found(auth_client, product):
    response = auth_client.post(
        items_url(999), json={'product_id': product.id, 'amount': 1}
    )

    assert response.status_code == HTTPStatus.NOT_FOUND
    assert response.json() == {'detail': 'Order not found'}


def test_add_item_product_not_found(auth_client, order):
    response = auth_client.post(
        items_url(order.id), json={'product_id': 999, 'amount': 1}
    )

    assert response.status_code == HTTPStatus.NOT_FOUND
    assert response.json() == {'detail': 'Product 999 not found'}


@pytest.mark.parametrize('amount', [0, -1])
def test_add_item_invalid_amount(auth_client, order, product, amount):
    response = auth_client.post(
        items_url(order.id), json={'product_id': product.id, 'amount': amount}
    )

    assert response.status_code == HTTPStatus.UNPROCESSABLE_ENTITY


@pytest.mark.asyncio
async def test_item_keeps_price_after_product_changes(
    auth_client, order, order_item, product
):
    auth_client.put(f'/api/v1/products/{product.id}', json={'price': '500.00'})

    (listed,) = auth_client.get('/api/v1/orders/').json()['orders']

    price = Decimal(listed['order_items'][0]['price_unit'])
    assert price == Decimal('99.90')


# --- PATCH ---


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ('amount', 'stock'),
    [(5, 7), (1, 11), (2, 10), (12, 0)],
    ids=['increase', 'decrease', 'same', 'entire-stock'],
)
async def test_update_item_adjusts_stock(
    auth_client, order, order_item, product, get_stock, amount, stock
):
    response = auth_client.patch(
        items_url(order.id, order_item.id), json={'amount': amount}
    )

    assert response.status_code == HTTPStatus.OK
    assert response.json()['order_items'][0]['amount'] == amount
    assert await get_stock(product.id) == stock


@pytest.mark.asyncio
async def test_update_item_insufficient_stock(
    auth_client, order, order_item, product, get_stock
):
    response = auth_client.patch(
        items_url(order.id, order_item.id), json={'amount': 13}
    )

    assert response.status_code == HTTPStatus.BAD_REQUEST
    assert response.json() == {'detail': "Insufficient stock for 'Anel'"}
    assert await get_stock(product.id) == 10


def test_update_item_invalid_amount(auth_client, order, order_item):
    response = auth_client.patch(
        items_url(order.id, order_item.id), json={'amount': 0}
    )

    assert response.status_code == HTTPStatus.UNPROCESSABLE_ENTITY


# --- DELETE ---


@pytest.mark.asyncio
async def test_delete_item_restores_stock(
    auth_client, session, order, order_item, product, get_stock
):
    response = auth_client.delete(items_url(order.id, order_item.id))

    assert response.status_code == HTTPStatus.NO_CONTENT
    count = await session.scalar(select(func.count()).select_from(OrderItem))
    assert count == 0
    assert await get_stock(product.id) == 12


# --- 404 em PATCH e DELETE ---


@pytest.mark.parametrize(
    ('method', 'body'), [('PATCH', {'amount': 1}), ('DELETE', None)]
)
def test_item_order_not_found(auth_client, order_item, method, body):
    response = auth_client.request(
        method, items_url(999, order_item.id), json=body
    )

    assert response.status_code == HTTPStatus.NOT_FOUND
    assert response.json() == {'detail': 'Order not found'}


@pytest.mark.parametrize(
    ('method', 'body'), [('PATCH', {'amount': 1}), ('DELETE', None)]
)
def test_item_not_found(auth_client, order, method, body):
    response = auth_client.request(method, items_url(order.id, 999), json=body)

    assert response.status_code == HTTPStatus.NOT_FOUND
    assert response.json() == {'detail': 'Order item not found'}


@pytest.mark.parametrize(
    ('method', 'body'), [('PATCH', {'amount': 1}), ('DELETE', None)]
)
def test_item_from_another_order(
    auth_client, other_order, order_item, method, body
):
    response = auth_client.request(
        method, items_url(other_order.id, order_item.id), json=body
    )

    assert response.status_code == HTTPStatus.NOT_FOUND
    assert response.json() == {'detail': 'Order item not found'}
