import pytest
from rest_framework.test import APIClient

from custom_auth.models import AccessRule
from user.models import Role, User

PASSWORD = "Str0ng!Pass9"


@pytest.fixture
def password():
    return PASSWORD


@pytest.fixture
def api():
    return APIClient()


@pytest.fixture
def roles(db):
    return {
        name: Role.objects.create(name=name) for name in ("admin", "viewer", "guest")
    }


@pytest.fixture
def entity_rule(roles):
    return AccessRule.objects.create(
        role=roles["viewer"], resource="entity", action="read"
    )


@pytest.fixture
def admin_user(roles):
    return User.objects.create_user(
        email="admin@test.io", password=PASSWORD, role=roles["admin"]
    )


@pytest.fixture
def viewer_user(roles):
    return User.objects.create_user(
        email="viewer@test.io", password=PASSWORD, role=roles["viewer"]
    )


@pytest.fixture
def guest_user(roles):
    return User.objects.create_user(
        email="guest@test.io", password=PASSWORD, role=roles["guest"]
    )


@pytest.fixture
def auth_client():
    def _login(user, password=PASSWORD):
        client = APIClient()
        resp = client.post(
            "/api/v1/auth/login",
            {"email": user.email, "password": password},
            format="json",
        )
        assert resp.status_code == 200, resp.data
        client.credentials(HTTP_AUTHORIZATION=f"Bearer {resp.data['access']}")
        return client

    return _login
