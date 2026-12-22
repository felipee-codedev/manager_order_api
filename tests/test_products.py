from decimal import Decimal
from http import HTTPStatus

import pytest

URL = '/api/v1/products/'


def test_create_product(auth_client, product_data):
    response = auth_client.post(URL, json=product_data)

    assert response.status_code == HTTPStatus.CREATED
    data = response.json()
    assert data['id'] == 1
    assert Decimal(data.pop('price')) == Decimal(product_data.pop('price'))
    assert product_data.items() <= data.items()


def test_create_product_without_description(auth_client, product_data):
    del product_data['description']

    response = auth_client.post(URL, json=product_data)

    assert response.status_code == HTTPStatus.CREATED
    assert response.json()['description'] is None


@pytest.mark.parametrize(
    ('field', 'value', 'detail'),
    [
        ('code_product', 'ANL-001', 'Product code already exists'),
        ('name_product', 'Anel', 'Name product already exists'),
    ],
)
def test_create_product_duplicated(
    auth_client, product, product_data, field, value, detail
):
    response = auth_client.post(URL, json=product_data | {field: value})

    assert response.status_code == HTTPStatus.BAD_REQUEST
    assert response.json() == {'detail': detail}


@pytest.mark.parametrize(
    ('field', 'value'),
    [('type', 'bronze'), ('amount', 'dez'), ('price', 'caro')],
)
def test_create_product_invalid_field(auth_client, product_data, field, value):
    response = auth_client.post(URL, json=product_data | {field: value})

    assert response.status_code == HTTPStatus.UNPROCESSABLE_ENTITY


def test_list_products_empty(auth_client):
    response = auth_client.get(URL)

    assert response.status_code == HTTPStatus.OK
    assert response.json() == {'products': [], 'offset': 0, 'limit': 10}


def test_list_products(auth_client, product, other_product):
    response = auth_client.get(URL)

    names = [p['name_product'] for p in response.json()['products']]
    assert names == ['Anel', 'Colar']


def test_list_products_pagination(auth_client, product, other_product):
    response = auth_client.get(URL, params={'offset': 1, 'limit': 1})

    data = response.json()
    assert [p['id'] for p in data['products']] == [other_product.id]
    assert (data['offset'], data['limit']) == (1, 1)


@pytest.mark.parametrize(
    ('search', 'expected'),
    [('anel', ['Anel']), ('col-', ['Colar']), ('brinco', [])],
)
def test_list_products_search(
    auth_client, product, other_product, search, expected
):
    response = auth_client.get(URL, params={'search': search})

    names = [p['name_product'] for p in response.json()['products']]
    assert names == expected


def test_list_products_invalid_limit(auth_client):
    response = auth_client.get(URL, params={'limit': 11})

    assert response.status_code == HTTPStatus.UNPROCESSABLE_ENTITY


def test_update_product(auth_client, product):
    response = auth_client.put(
        f'{URL}{product.id}',
        json={
            'name_product': 'Anel novo',
            'code_product': 'ANL-002',
            'price': '120.50',
        },
    )

    assert response.status_code == HTTPStatus.OK
    data = response.json()
    assert data['name_product'] == 'Anel novo'
    assert data['code_product'] == 'ANL-002'
    assert Decimal(data['price']) == Decimal('120.50')
    assert data['amount'] == 10
    assert data['type'] == 'prata'


def test_update_product_with_own_data(auth_client, product):
    response = auth_client.put(
        f'{URL}{product.id}',
        json={
            'name_product': product.name_product,
            'code_product': product.code_product,
        },
    )

    assert response.status_code == HTTPStatus.OK


@pytest.mark.parametrize(
    ('payload', 'detail'),
    [
        ({'name_product': 'Colar'}, 'Name product already exists'),
        ({'code_product': 'COL-001'}, 'Code product already exists'),
    ],
)
def test_update_product_duplicated(
    auth_client, product, other_product, payload, detail
):
    response = auth_client.put(f'{URL}{product.id}', json=payload)

    assert response.status_code == HTTPStatus.BAD_REQUEST
    assert response.json() == {'detail': detail}


def test_update_product_not_found(auth_client):
    response = auth_client.put(f'{URL}999', json={'amount': 1})

    assert response.status_code == HTTPStatus.NOT_FOUND
    assert response.json() == {'detail': 'Product not found'}


def test_delete_product(auth_client, product):
    response = auth_client.delete(f'{URL}{product.id}')

    assert response.status_code == HTTPStatus.NO_CONTENT
    assert auth_client.get(URL).json()['products'] == []


def test_delete_product_not_found(auth_client):
    response = auth_client.delete(f'{URL}999')

    assert response.status_code == HTTPStatus.NOT_FOUND
    assert response.json() == {'detail': 'Product not found'}
