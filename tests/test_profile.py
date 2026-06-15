import pytest
from django.urls import reverse

pytestmark = pytest.mark.django_db

PROFILE = reverse("profile")
PASSWORD_URL = reverse("change_password")
SELF_DELETE = reverse("user_self_delete")

NEW_PASSWORD = "NewStr0ng!Pass9"


class TestProfileRead:
    def test_get(self, auth_client, viewer_user):
        resp = auth_client(viewer_user).get(PROFILE)
        assert resp.status_code == 200
        assert resp.data["email"] == viewer_user.email

    def test_anonymous(self, api):
        assert api.get(PROFILE).status_code == 401


class TestProfileUpdate:
    def test_updates_names(self, auth_client, viewer_user):
        resp = auth_client(viewer_user).patch(
            PROFILE, {"first_name": "Новое", "middle_name": "Отчество"}, format="json"
        )
        assert resp.status_code == 200
        assert resp.data["first_name"] == "Новое"
        assert resp.data["middle_name"] == "Отчество"

    def test_role_is_readonly(self, auth_client, viewer_user):
        resp = auth_client(viewer_user).patch(
            PROFILE, {"first_name": "X", "role": "admin"}, format="json"
        )
        assert resp.status_code == 200
        assert resp.data["role"] == "viewer"


class TestPasswordChange:
    def _payload(self, old):
        return {
            "old_password": old,
            "new_password": NEW_PASSWORD,
            "new_password_confirm": NEW_PASSWORD,
        }

    def test_success(self, auth_client, viewer_user, password):
        resp = auth_client(viewer_user).post(
            PASSWORD_URL, self._payload(password), format="json"
        )
        assert resp.status_code == 200

    def test_wrong_old_password(self, auth_client, viewer_user):
        resp = auth_client(viewer_user).post(
            PASSWORD_URL, self._payload("WrongPass99!"), format="json"
        )
        assert resp.status_code == 400

    def test_revokes_other_sessions(self, auth_client, viewer_user, password):
        client_a = auth_client(viewer_user)
        client_b = auth_client(viewer_user)

        assert (
            client_a.post(
                PASSWORD_URL, self._payload(password), format="json"
            ).status_code
            == 200
        )
        assert client_a.get(PROFILE).status_code == 200
        assert client_b.get(PROFILE).status_code == 401


class TestSelfDelete:
    def test_blocks_login(self, auth_client, api, viewer_user, password):
        assert auth_client(viewer_user).post(SELF_DELETE).status_code == 200
        resp = api.post(
            reverse("login"),
            {"email": viewer_user.email, "password": password},
            format="json",
        )
        assert resp.status_code == 401
