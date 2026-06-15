import pytest
from django.urls import reverse

pytestmark = pytest.mark.django_db


def role_url(user):
    return reverse("change_role", args=[user.pk])


def delete_url(user):
    return reverse("user_delete", args=[user.pk])


def restore_url(user):
    return reverse("user_restore", args=[user.pk])


class TestChangeRole:
    def test_as_admin(self, auth_client, admin_user, guest_user):
        resp = auth_client(admin_user).post(
            role_url(guest_user), {"role": "viewer"}, format="json"
        )
        assert resp.status_code == 200
        guest_user.refresh_from_db()
        assert guest_user.role.name == "viewer"

    def test_forbidden_for_non_admin(self, auth_client, viewer_user, guest_user):
        resp = auth_client(viewer_user).post(
            role_url(guest_user), {"role": "admin"}, format="json"
        )
        assert resp.status_code == 403

    def test_unauthorized_for_anonymous(self, api, guest_user):
        resp = api.post(role_url(guest_user), {"role": "admin"}, format="json")
        assert resp.status_code == 401

    def test_unknown_role(self, auth_client, admin_user, guest_user):
        resp = auth_client(admin_user).post(
            role_url(guest_user), {"role": "superhero"}, format="json"
        )
        assert resp.status_code == 400

    def test_missing_user(self, auth_client, admin_user):
        resp = auth_client(admin_user).post(
            reverse("change_role", args=[999999]), {"role": "viewer"}, format="json"
        )
        assert resp.status_code == 404


class TestUserDeletion:
    def test_admin_soft_deletes(self, auth_client, admin_user, guest_user):
        resp = auth_client(admin_user).delete(delete_url(guest_user))
        assert resp.status_code == 200
        guest_user.refresh_from_db()
        assert guest_user.is_active is False

    def test_forbidden_for_non_admin(self, auth_client, viewer_user, guest_user):
        assert (
            auth_client(viewer_user).delete(delete_url(guest_user)).status_code == 403
        )

    def test_restore(self, auth_client, admin_user, guest_user):
        client = auth_client(admin_user)
        client.delete(delete_url(guest_user))
        resp = client.post(restore_url(guest_user))
        assert resp.status_code == 200
        guest_user.refresh_from_db()
        assert guest_user.is_active is True
