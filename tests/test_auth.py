import pytest
from django.urls import reverse
from rest_framework.test import APIClient

pytestmark = pytest.mark.django_db

REGISTER = reverse("register")
LOGIN = reverse("login")
REFRESH = reverse("refresh")
LOGOUT = reverse("logout")
ENTITIES = reverse("mock_entities_list")


class TestRegistration:
    def test_success(self, api, password):
        resp = api.post(
            REGISTER,
            {
                "email": "new@test.io",
                "first_name": "Имя",
                "middle_name": "Отчество",
                "last_name": "Фамилия",
                "password": password,
                "password_confirm": password,
            },
            format="json",
        )
        assert resp.status_code == 201

    def test_password_mismatch(self, api, password):
        resp = api.post(
            REGISTER,
            {
                "email": "x@test.io",
                "password": password,
                "password_confirm": "Other!Pass99",
            },
            format="json",
        )
        assert resp.status_code == 400

    def test_weak_password(self, api):
        resp = api.post(
            REGISTER,
            {"email": "x@test.io", "password": "12345", "password_confirm": "12345"},
            format="json",
        )
        assert resp.status_code == 400


class TestLogin:
    def test_success(self, api, viewer_user, password):
        resp = api.post(
            LOGIN, {"email": viewer_user.email, "password": password}, format="json"
        )
        assert resp.status_code == 200
        assert "access" in resp.data and "refresh" in resp.data

    def test_wrong_password(self, api, viewer_user):
        resp = api.post(
            LOGIN,
            {"email": viewer_user.email, "password": "WrongPass99!"},
            format="json",
        )
        assert resp.status_code == 401


class TestRefresh:
    def test_success(self, api, viewer_user, password):
        tokens = api.post(
            LOGIN, {"email": viewer_user.email, "password": password}, format="json"
        ).data
        resp = api.post(REFRESH, {"refresh": tokens["refresh"]}, format="json")
        assert resp.status_code == 200
        assert "access" in resp.data

    def test_invalid_token(self, api):
        assert (
            api.post(REFRESH, {"refresh": "garbage"}, format="json").status_code == 401
        )

    def test_missing_field(self, api):
        assert api.post(REFRESH, {}, format="json").status_code == 400


class TestLogout:
    def test_revokes_session(self, auth_client, viewer_user, entity_rule):
        client = auth_client(viewer_user)
        assert client.post(LOGOUT).status_code == 200
        assert client.get(ENTITIES).status_code == 401


class TestTokenSecurity:
    def test_tampered_token_rejected(self, api, viewer_user, entity_rule, password):
        token = api.post(
            LOGIN, {"email": viewer_user.email, "password": password}, format="json"
        ).data["access"]
        client = APIClient()
        client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}x")
        assert client.get(ENTITIES).status_code == 401
