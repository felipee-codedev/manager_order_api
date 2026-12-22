from http import HTTPStatus

import pytest

URL = '/api/v1/orders/'


def ids(response):
    return [o['id'] for o in response.json()['orders']]


def test_create_order(auth_client, reseller):
    payload = {
        'reseller_id': reseller.id,
        'status': 'pending',
        'description': 'Pedido novo',
    }

    response = auth_client.post(URL, json=payload)

    assert response.status_code == HTTPStatus.CREATED
    data = response.json()
    assert payload.items() <= data.items()
    assert data['order_items'] == []


def test_create_order_reseller_not_found(auth_client):
    response = auth_client.post(
        URL, json={'reseller_id': 999, 'status': 'pending'}
    )

    assert response.status_code == HTTPStatus.NOT_FOUND
    assert response.json() == {'detail': 'Reseller not found'}


@pytest.mark.parametrize(
    'payload',
    [
        {'status': 'pending'},
        {'reseller_id': 1},
        {'reseller_id': 1, 'status': 'unknown'},
    ],
)
def test_create_order_invalid_payload(auth_client, reseller, payload):
    response = auth_client.post(URL, json=payload)

    assert response.status_code == HTTPStatus.UNPROCESSABLE_ENTITY


def test_list_orders_empty(auth_client):
    response = auth_client.get(URL)

    assert response.status_code == HTTPStatus.OK
    assert response.json() == {'orders': [], 'offset': 0, 'limit': 10}


def test_list_orders_with_items(auth_client, order, other_order, order_item):
    response = auth_client.get(URL)

    assert response.status_code == HTTPStatus.OK
    first, second = response.json()['orders']
    assert first['id'] == order.id
    assert [i['id'] for i in first['order_items']] == [order_item.id]
    assert second['id'] == other_order.id
    assert second['order_items'] == []


def test_list_orders_search_by_status(auth_client, order, other_order):
    response = auth_client.get(URL, params={'search': 'complet'})

    assert ids(response) == [other_order.id]


def test_list_orders_pagination(auth_client, order, other_order):
    response = auth_client.get(URL, params={'offset': 1, 'limit': 1})

    assert ids(response) == [other_order.id]


@pytest.mark.parametrize(
    'params', [{'offset': -1}, {'limit': 0}, {'limit': 101}]
)
def test_list_orders_invalid_pagination(auth_client, params):
    response = auth_client.get(URL, params=params)

    assert response.status_code == HTTPStatus.UNPROCESSABLE_ENTITY


def test_update_order(auth_client, order, order_item):
    response = auth_client.put(
        f'{URL}{order.id}',
        json={'status': 'processing', 'description': 'Alterado'},
    )

    assert response.status_code == HTTPStatus.OK
    data = response.json()
    assert data['status'] == 'processing'
    assert data['description'] == 'Alterado'
    assert [i['id'] for i in data['order_items']] == [order_item.id]


def test_update_order_partial_keeps_other_fields(auth_client, order):
    response = auth_client.put(
        f'{URL}{order.id}', json={'status': 'cancelled'}
    )

    assert response.status_code == HTTPStatus.OK
    assert response.json()['status'] == 'cancelled'
    assert response.json()['description'] == 'Primeiro pedido'


def test_update_order_invalid_status(auth_client, order):
    response = auth_client.put(f'{URL}{order.id}', json={'status': 'unknown'})

    assert response.status_code == HTTPStatus.UNPROCESSABLE_ENTITY


def test_update_order_not_found(auth_client):
    response = auth_client.put(f'{URL}999', json={'status': 'completed'})

    assert response.status_code == HTTPStatus.NOT_FOUND
    assert response.json() == {'detail': 'Order not found'}


def test_delete_order(auth_client, order):
    response = auth_client.delete(f'{URL}{order.id}')

    assert response.status_code == HTTPStatus.NO_CONTENT
    assert ids(auth_client.get(URL)) == []


def test_delete_order_with_items(auth_client, order, order_item):
    response = auth_client.delete(f'{URL}{order.id}')

    assert response.status_code == HTTPStatus.BAD_REQUEST
    assert response.json() == {
        'detail': 'Cannot delete order with associated order_items'
    }
    assert ids(auth_client.get(URL)) == [order.id]


def test_delete_order_not_found(auth_client):
    response = auth_client.delete(f'{URL}999')

    assert response.status_code == HTTPStatus.NOT_FOUND
    assert response.json() == {'detail': 'Order not found'}
