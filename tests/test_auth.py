import re
from datetime import datetime, timedelta, timezone
from http import HTTPStatus
from http.cookies import SimpleCookie

import jwt
import pytest
from fastapi import HTTPException

from order_manager_api.app import app
from order_manager_api.core.security import (
    authenticate_user,
    create_access_token,
    hash_password,
    settings,
    verify_password,
    verify_token,
)

TOKEN_URL = '/api/v1/auth/token'
REFRESH_URL = '/api/v1/auth/refresh_token'
LOGOUT_URL = '/api/v1/auth/logout'
COOKIE_NAME = 'access_token'

PUBLIC_ROUTES = {
    ('GET', '/'),
    ('POST', TOKEN_URL),
    ('POST', LOGOUT_URL),
}

# Lidas da aplicação: uma rota nova entra nos testes de acesso sozinha.
ALL_ROUTES = {
    (method.upper(), path)
    for path, methods in app.openapi()['paths'].items()
    for method in methods
}
PRIVATE_ROUTES = sorted(ALL_ROUTES - PUBLIC_ROUTES)


def bearer(token):
    return {'Authorization': f'Bearer {token}'}


def get_auth_cookie(response):
    return SimpleCookie(response.headers['set-cookie'])[COOKIE_NAME]


def assert_auth_cookie(response, user):
    cookie = get_auth_cookie(response)

    assert verify_token(cookie.value)['sub'] == str(user.id)
    assert cookie['httponly']
    assert cookie['samesite'] == 'lax'
    assert cookie['path'] == '/api'
    assert int(cookie['max-age']) == settings.JWT_EXPIRATION_MINUTES * 60


@pytest.fixture
def cookie_client(client, user, user_password):
    # O cookie do login fica no client, como no navegador.
    client.post(
        TOKEN_URL, json={'email': user.email, 'password': user_password}
    )
    return client


def test_root(client):
    response = client.get('/')

    assert response.status_code == HTTPStatus.OK
    assert response.json() == {'message': 'Welcome to the Order Manager API!'}


# --- funções de segurança ---


def test_hash_and_verify_password():
    hashed = hash_password('secret')

    assert hashed != 'secret'
    assert verify_password('secret', hashed)
    assert not verify_password('wrong', hashed)


def test_hash_password_uses_random_salt():
    assert hash_password('secret') != hash_password('secret')


def test_create_access_token():
    data = {'sub': '1'}
    before = datetime.now(timezone.utc)

    payload = verify_token(create_access_token(data))

    assert payload['sub'] == '1'
    expires_in = payload['exp'] - before.timestamp()
    assert expires_in == pytest.approx(
        settings.JWT_EXPIRATION_MINUTES * 60, abs=5
    )
    assert data == {'sub': '1'}


def test_verify_token_expired():
    expired = jwt.encode(
        {'sub': '1', 'exp': datetime.now(timezone.utc) - timedelta(minutes=1)},
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
    )

    with pytest.raises(HTTPException) as exc:
        verify_token(expired)

    assert exc.value.status_code == HTTPStatus.UNAUTHORIZED
    assert exc.value.detail == 'Token has expired'


def test_verify_token_wrong_signature():
    forged = jwt.encode(
        {'sub': '1'},
        'another-secret-key-with-at-least-32-bytes',
        algorithm=settings.JWT_ALGORITHM,
    )

    with pytest.raises(HTTPException) as exc:
        verify_token(forged)

    assert exc.value.status_code == HTTPStatus.UNAUTHORIZED
    assert exc.value.detail == 'Invalid token'


@pytest.mark.asyncio
async def test_authenticate_user(session, user, user_password):
    result = await authenticate_user(user.email, user_password, session)

    assert result.id == user.id


@pytest.mark.asyncio
async def test_authenticate_user_invalid_credentials(
    session, user, user_password
):
    assert await authenticate_user(user.email, 'wrong', session) is None
    assert (
        await authenticate_user('no@example.com', user_password, session)
        is None
    )


# --- POST /token ---


def test_login(client, user, user_password):
    response = client.post(
        TOKEN_URL, json={'email': user.email, 'password': user_password}
    )

    assert response.status_code == HTTPStatus.OK
    # O token não pode ir no corpo: o JavaScript conseguiria ler.
    assert response.json() == {'message': 'Logged in'}
    assert_auth_cookie(response, user)


@pytest.mark.parametrize(
    ('email', 'password'),
    [('alice@example.com', 'wrong'), ('no@example.com', 'secret123')],
)
def test_login_invalid_credentials(client, user, email, password):
    response = client.post(
        TOKEN_URL, json={'email': email, 'password': password}
    )

    assert response.status_code == HTTPStatus.UNAUTHORIZED
    assert response.json() == {'detail': 'Invalid email or password'}
    assert response.headers['WWW-Authenticate'] == 'Bearer'
    assert 'set-cookie' not in response.headers


def test_login_invalid_payload(client):
    response = client.post(TOKEN_URL, json={'email': 'invalid'})

    assert response.status_code == HTTPStatus.UNPROCESSABLE_ENTITY


# --- POST /refresh_token ---


def test_refresh_token(client, user, auth_headers):
    response = client.post(REFRESH_URL, headers=auth_headers)

    assert response.status_code == HTTPStatus.OK
    assert response.json() == {'message': 'Token refreshed'}
    assert_auth_cookie(response, user)


def test_refresh_token_with_cookie(cookie_client, user):
    response = cookie_client.post(REFRESH_URL)

    assert response.status_code == HTTPStatus.OK
    assert_auth_cookie(response, user)


def test_refresh_token_with_invalid_cookie(client):
    client.cookies.set(COOKIE_NAME, 'not-a-jwt')

    response = client.post(REFRESH_URL)

    assert response.status_code == HTTPStatus.UNAUTHORIZED
    assert response.json() == {'detail': 'Invalid token'}


def test_bearer_takes_precedence_over_cookie(cookie_client):
    response = cookie_client.post(REFRESH_URL, headers=bearer('not-a-jwt'))

    assert response.status_code == HTTPStatus.UNAUTHORIZED
    assert response.json() == {'detail': 'Invalid token'}


def test_refresh_token_without_credentials(client):
    response = client.post(REFRESH_URL)

    assert response.status_code == HTTPStatus.UNAUTHORIZED


def test_refresh_token_malformed(client):
    response = client.post(REFRESH_URL, headers=bearer('not-a-jwt'))

    assert response.status_code == HTTPStatus.UNAUTHORIZED
    assert response.json() == {'detail': 'Invalid token'}


@pytest.mark.parametrize(
    ('payload', 'detail'),
    [
        ({}, 'Invalid token: missing user ID'),
        ({'sub': 'abc'}, 'Invalid token: user ID must be an integer'),
        ({'sub': '999'}, 'User not found'),
    ],
)
def test_refresh_token_invalid_subject(client, payload, detail):
    response = client.post(
        REFRESH_URL, headers=bearer(create_access_token(payload))
    )

    assert response.status_code == HTTPStatus.UNAUTHORIZED
    assert response.json() == {'detail': detail}


def test_refresh_token_of_deleted_user(
    client, user, auth_headers, admin_headers
):
    client.delete(f'/api/v1/users/{user.id}', headers=admin_headers)

    response = client.post(REFRESH_URL, headers=auth_headers)

    assert response.status_code == HTTPStatus.UNAUTHORIZED
    assert response.json() == {'detail': 'User not found'}


# --- POST /logout ---


def test_logout(cookie_client):
    response = cookie_client.post(LOGOUT_URL)

    assert response.status_code == HTTPStatus.OK
    assert response.json() == {'message': 'Logged out'}
    cookie = get_auth_cookie(response)
    assert not cookie.value
    assert cookie['max-age'] == '0'
    assert cookie['path'] == '/api'

    response = cookie_client.post(REFRESH_URL)

    assert response.status_code == HTTPStatus.UNAUTHORIZED
    assert response.json() == {'detail': 'Not authenticated'}


# --- acesso às rotas ---


def request_route(client, method, path, **kwargs):
    return client.request(method, re.sub(r'{\w+}', '1', path), **kwargs)


def test_public_routes_exist():
    assert PUBLIC_ROUTES < ALL_ROUTES


@pytest.mark.parametrize(('method', 'path'), sorted(PUBLIC_ROUTES))
def test_public_route_does_not_require_token(client, method, path):
    response = request_route(client, method, path)

    assert response.status_code in {
        HTTPStatus.OK,
        HTTPStatus.UNPROCESSABLE_ENTITY,
    }


@pytest.mark.parametrize(('method', 'path'), PRIVATE_ROUTES)
def test_private_route_without_token(client, method, path):
    response = request_route(client, method, path)

    assert response.status_code == HTTPStatus.UNAUTHORIZED
    assert response.json() == {'detail': 'Not authenticated'}


@pytest.mark.parametrize(('method', 'path'), PRIVATE_ROUTES)
def test_private_route_with_invalid_token(client, method, path):
    response = request_route(client, method, path, headers=bearer('not-a-jwt'))

    assert response.status_code == HTTPStatus.UNAUTHORIZED
    assert response.json() == {'detail': 'Invalid token'}


@pytest.mark.parametrize(('method', 'path'), PRIVATE_ROUTES)
def test_private_route_with_expired_token(client, user, method, path):
    expired = jwt.encode(
        {
            'sub': str(user.id),
            'exp': datetime.now(timezone.utc) - timedelta(minutes=1),
        },
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
    )

    response = request_route(client, method, path, headers=bearer(expired))

    assert response.status_code == HTTPStatus.UNAUTHORIZED
    assert response.json() == {'detail': 'Token has expired'}
