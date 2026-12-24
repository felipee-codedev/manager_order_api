from http import HTTPStatus

import pytest
from sqlalchemy import select

from order_manager_api.core.security import verify_password
from order_manager_api.models import User

URL = '/api/v1/users/'


@pytest.mark.asyncio
async def test_create_user(admin_client, session, user_data):
    response = admin_client.post(URL, json=user_data)

    assert response.status_code == HTTPStatus.CREATED
    data = response.json()
    assert data['username'] == user_data['username']
    assert data['email'] == user_data['email']
    assert 'password' not in data

    stored_password = await session.scalar(
        select(User.password).where(User.id == data['id'])
    )
    assert stored_password != user_data['password']
    assert verify_password(user_data['password'], stored_password)


@pytest.mark.parametrize(
    ('field', 'value', 'detail'),
    [
        ('email', 'alice@example.com', 'Email already exists'),
        ('username', 'alice', 'Username already exists'),
    ],
)
def test_create_user_duplicated(
    admin_client, user, user_data, field, value, detail
):
    response = admin_client.post(URL, json=user_data | {field: value})

    assert response.status_code == HTTPStatus.BAD_REQUEST
    assert response.json() == {'detail': detail}


def test_create_user_invalid_email(admin_client, user_data):
    response = admin_client.post(URL, json=user_data | {'email': 'invalid'})

    assert response.status_code == HTTPStatus.UNPROCESSABLE_ENTITY


@pytest.mark.parametrize('field', ['username', 'email', 'password', 'role'])
def test_create_user_missing_field(admin_client, user_data, field):
    del user_data[field]

    response = admin_client.post(URL, json=user_data)

    assert response.status_code == HTTPStatus.UNPROCESSABLE_ENTITY


@pytest.mark.asyncio
@pytest.mark.parametrize('role', ['user', 'admin'])
async def test_create_user_requires_admin(
    auth_client, session, user_data, role
):
    response = auth_client.post(URL, json=user_data | {'role': role})

    assert response.status_code == HTTPStatus.FORBIDDEN
    saved_id = await session.scalar(
        select(User.id).where(User.email == user_data['email'])
    )
    assert saved_id is None


def test_list_users_default_pagination(auth_client):
    response = auth_client.get(URL)

    assert response.status_code == HTTPStatus.OK
    assert response.json()['offset'] == 0
    assert response.json()['limit'] == 10


def test_list_users(auth_client, user, other_user):
    response = auth_client.get(URL)

    assert response.status_code == HTTPStatus.OK
    users = response.json()['users']
    assert [u['username'] for u in users] == ['alice', 'bob']
    assert all('password' not in u for u in users)


def test_list_users_pagination(auth_client, user, other_user):
    response = auth_client.get(URL, params={'offset': 1, 'limit': 1})

    data = response.json()
    assert [u['id'] for u in data['users']] == [other_user.id]
    assert data['offset'] == 1
    assert data['limit'] == 1


@pytest.mark.parametrize(
    ('search', 'expected'),
    [
        ('ali', ['alice']),
        ('bob@', ['bob']),
        ('example.com', ['alice', 'bob']),
        ('nobody', []),
    ],
)
def test_list_users_search(auth_client, user, other_user, search, expected):
    response = auth_client.get(URL, params={'search': search})

    assert [u['username'] for u in response.json()['users']] == expected


@pytest.mark.parametrize(
    'params', [{'offset': -1}, {'limit': 0}, {'limit': 11}]
)
def test_list_users_invalid_pagination(auth_client, params):
    response = auth_client.get(URL, params=params)

    assert response.status_code == HTTPStatus.UNPROCESSABLE_ENTITY


def test_update_user(admin_client, user):
    response = admin_client.put(
        f'{URL}{user.id}',
        json={'username': 'alice2', 'email': 'alice2@example.com'},
    )

    assert response.status_code == HTTPStatus.OK
    data = response.json()
    assert data['id'] == user.id
    assert data['username'] == 'alice2'
    assert data['email'] == 'alice2@example.com'


def test_update_user_partial_keeps_other_fields(admin_client, user):
    response = admin_client.put(f'{URL}{user.id}', json={'username': 'alice2'})

    assert response.status_code == HTTPStatus.OK
    assert response.json()['username'] == 'alice2'
    assert response.json()['email'] == 'alice@example.com'


def test_update_user_with_unchanged_data(admin_client, user):
    response = admin_client.put(
        f'{URL}{user.id}',
        json={'username': user.username, 'email': user.email},
    )

    assert response.status_code == HTTPStatus.OK


@pytest.mark.asyncio
async def test_update_user_password_is_hashed(admin_client, session, user):
    response = admin_client.put(
        f'{URL}{user.id}', json={'password': 'changed123'}
    )

    assert response.status_code == HTTPStatus.OK
    stored_password = await session.scalar(
        select(User.password).where(User.id == user.id)
    )
    assert stored_password != 'changed123'
    assert verify_password('changed123', stored_password)


@pytest.mark.parametrize(
    ('payload', 'detail'),
    [
        ({'username': 'bob'}, 'Username already exists'),
        ({'email': 'bob@example.com'}, 'Email already exists'),
    ],
)
def test_update_user_duplicated(
    admin_client, user, other_user, payload, detail
):
    response = admin_client.put(f'{URL}{user.id}', json=payload)

    assert response.status_code == HTTPStatus.BAD_REQUEST
    assert response.json() == {'detail': detail}


def test_update_user_not_found(admin_client):
    response = admin_client.put(f'{URL}999', json={'username': 'ghost'})

    assert response.status_code == HTTPStatus.NOT_FOUND
    assert response.json() == {'detail': 'User not found'}


def test_update_nonexistent_user_is_forbidden(auth_client):
    response = auth_client.put(f'{URL}999', json={'username': 'ghost'})

    assert response.status_code == HTTPStatus.FORBIDDEN


def test_delete_user(admin_client, user):
    response = admin_client.delete(f'{URL}{user.id}')

    assert response.status_code == HTTPStatus.NO_CONTENT
    users = admin_client.get(URL).json()['users']
    assert user.id not in [u['id'] for u in users]


def test_delete_user_not_found(admin_client):
    response = admin_client.delete(f'{URL}999')

    assert response.status_code == HTTPStatus.NOT_FOUND
    assert response.json() == {'detail': 'User not found'}


def test_delete_nonexistent_user_is_forbidden(auth_client):
    response = auth_client.delete(f'{URL}999')

    assert response.status_code == HTTPStatus.FORBIDDEN


# --- um usuário não pode mexer na conta de outro ---


@pytest.mark.asyncio
@pytest.mark.parametrize(
    'payload',
    [
        {'username': 'hacked'},
        {'email': 'hacked@example.com'},
        {'password': 'hacked123'},
    ],
    ids=['username', 'email', 'password'],
)
async def test_update_another_user_is_forbidden(
    auth_client, session, other_user, payload
):
    query = select(User.username, User.email, User.password).where(
        User.id == other_user.id
    )
    before = (await session.execute(query)).one()

    response = auth_client.put(f'{URL}{other_user.id}', json=payload)

    assert response.status_code == HTTPStatus.FORBIDDEN
    session.expunge_all()
    assert (await session.execute(query)).one() == before


@pytest.mark.asyncio
async def test_delete_another_user_is_forbidden(
    auth_client, session, other_user
):
    response = auth_client.delete(f'{URL}{other_user.id}')

    assert response.status_code == HTTPStatus.FORBIDDEN
    saved_id = await session.scalar(
        select(User.id).where(User.id == other_user.id)
    )
    assert saved_id == other_user.id
