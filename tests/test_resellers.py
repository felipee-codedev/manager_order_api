from http import HTTPStatus

import pytest

URL = '/api/v1/resellers/'


def update(auth_client, reseller_id, payload):
    return auth_client.put(f'{URL}{reseller_id}', json=payload)


def names(response):
    return [r['name'] for r in response.json()['resellers']]


def test_create_reseller(auth_client, reseller_data):
    response = auth_client.post(URL, json=reseller_data)

    assert response.status_code == HTTPStatus.CREATED
    data = response.json()
    assert data['id'] == 1
    # 'commission' não faz parte do schema público
    del reseller_data['commission']
    assert reseller_data.items() <= data.items()


@pytest.mark.parametrize(
    ('field', 'value', 'detail'),
    [
        ('name', 'Ana Silva', 'Reseller Already exists'),
        ('cpf', '111.111.111-11', 'CPF Already exists'),
        ('phone', '11911111111', 'Phone Already exists'),
        ('email', 'ana@example.com', 'Email Already exists'),
    ],
)
def test_create_reseller_duplicated(
    auth_client, reseller, reseller_data, field, value, detail
):
    response = auth_client.post(URL, json=reseller_data | {field: value})

    assert response.status_code == HTTPStatus.BAD_REQUEST
    assert response.json() == {'detail': detail}


@pytest.mark.parametrize(
    ('field', 'value'),
    [
        ('email', 'invalid'),
        ('city', 'Gotham'),
        ('state', 'XX'),
        ('commission', '99%'),
    ],
)
def test_create_reseller_invalid_field(
    auth_client, reseller_data, field, value
):
    response = auth_client.post(URL, json=reseller_data | {field: value})

    assert response.status_code == HTTPStatus.UNPROCESSABLE_ENTITY


def test_list_resellers_empty(auth_client):
    response = auth_client.get(URL)

    assert response.status_code == HTTPStatus.OK
    assert response.json()['resellers'] == []


def test_list_resellers(auth_client, reseller, other_reseller):
    response = auth_client.get(URL, params={'limit': 10})

    assert names(response) == ['Ana Silva', 'Bruno Lima']


def test_list_resellers_pagination(auth_client, reseller, other_reseller):
    response = auth_client.get(URL, params={'offset': 1, 'limit': 1})

    assert names(response) == ['Bruno Lima']
    assert response.json()['offset'] == 1
    assert response.json()['limit'] == 1


@pytest.mark.parametrize(
    ('search', 'expected'),
    [('ana', ['Ana Silva']), ('bruno@', ['Bruno Lima']), ('zzz', [])],
)
def test_list_resellers_search(
    auth_client, reseller, other_reseller, search, expected
):
    response = auth_client.get(URL, params={'search': search, 'limit': 10})

    assert names(response) == expected


@pytest.mark.parametrize(
    ('status_active', 'expected'),
    [
        (True, ['Ana Silva']),
        (False, ['Bruno Lima']),
    ],
)
def test_list_resellers_status_filter(
    auth_client, reseller, other_reseller, status_active, expected
):
    response = auth_client.get(
        URL, params={'status_active': status_active, 'limit': 10}
    )

    assert response.status_code == HTTPStatus.OK
    assert names(response) == expected


def test_update_reseller(auth_client, reseller):
    payload = {
        'name': 'Ana Maria',
        'cpf': '444.444.444-44',
        'phone': '11944444444',
        'email': 'anamaria@example.com',
        'state': 'PR',
        'city': 'Curitiba',
    }

    response = update(auth_client, reseller.id, payload)

    assert response.status_code == HTTPStatus.OK
    data = response.json()
    assert payload.items() <= data.items()
    assert data['address'] == 'Rua A, 1'


@pytest.mark.parametrize(
    ('field', 'value', 'detail'),
    [
        ('name', 'Bruno Lima', 'Name already exist'),
        ('cpf', '222.222.222-22', 'CPF already exist'),
        ('phone', '21922222222', 'Phone already exist'),
        ('email', 'bruno@example.com', 'Email already exist'),
    ],
)
def test_update_reseller_duplicated(
    auth_client, reseller, other_reseller, field, value, detail
):
    response = update(auth_client, reseller.id, {'state': 'SP', field: value})

    assert response.status_code == HTTPStatus.BAD_REQUEST
    assert response.json() == {'detail': detail}


def test_update_reseller_not_found(auth_client):
    response = update(auth_client, 999, {'state': 'SP'})

    assert response.status_code == HTTPStatus.NOT_FOUND
    assert response.json() == {'detail': 'Reseller not found'}


def test_update_reseller_uses_id_from_path(auth_client, reseller):
    response = update(auth_client, reseller.id, {'state': 'RJ'})

    assert response.status_code == HTTPStatus.OK
    assert response.json()['id'] == reseller.id
    assert response.json()['state'] == 'RJ'


def test_update_reseller_partial_without_state(auth_client, reseller):
    response = update(auth_client, reseller.id, {'name': 'Ana Maria'})

    assert response.status_code == HTTPStatus.OK


def test_delete_reseller(auth_client, reseller):
    response = auth_client.delete(f'{URL}{reseller.id}')

    assert response.status_code == HTTPStatus.NO_CONTENT
    assert auth_client.get(URL).json()['resellers'] == []


def test_delete_reseller_with_orders(auth_client, reseller, order):
    response = auth_client.delete(f'{URL}{reseller.id}')

    assert response.status_code == HTTPStatus.BAD_REQUEST
    assert response.json() == {
        'detail': 'Cannot delete reseller with associated order'
    }
    assert names(auth_client.get(URL)) == ['Ana Silva']


def test_delete_reseller_not_found(auth_client):
    response = auth_client.delete(f'{URL}999')

    assert response.status_code == HTTPStatus.NOT_FOUND
    assert response.json() == {'detail': 'Reseller not found'}
