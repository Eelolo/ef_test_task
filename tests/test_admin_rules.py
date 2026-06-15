import pytest
from django.urls import reverse

pytestmark = pytest.mark.django_db

RULES = reverse("access_rule_list_create")
ENTITIES = reverse("mock_entities_list")


class TestAccessRulesAccess:
    def test_list_as_admin(self, auth_client, admin_user, entity_rule):
        resp = auth_client(admin_user).get(RULES)
        assert resp.status_code == 200
        assert len(resp.data) >= 1

    def test_list_forbidden_for_non_admin(self, auth_client, viewer_user):
        assert auth_client(viewer_user).get(RULES).status_code == 403

    def test_list_unauthorized_for_anonymous(self, api):
        assert api.get(RULES).status_code == 401


class TestAccessRulesMutation:
    def test_create_grants_access(self, auth_client, admin_user, guest_user, roles):
        assert auth_client(guest_user).get(ENTITIES).status_code == 403

        resp = auth_client(admin_user).post(
            RULES,
            {"role": roles["guest"].pk, "resource": "entity", "action": "read"},
            format="json",
        )
        assert resp.status_code == 201
        assert auth_client(guest_user).get(ENTITIES).status_code == 200

    def test_create_duplicate_rejected(
        self, auth_client, admin_user, roles, entity_rule
    ):
        resp = auth_client(admin_user).post(
            RULES,
            {"role": roles["viewer"].pk, "resource": "entity", "action": "read"},
            format="json",
        )
        assert resp.status_code == 400

    def test_delete_revokes_access(
        self, auth_client, admin_user, viewer_user, entity_rule
    ):
        resp = auth_client(admin_user).delete(
            reverse("access_rule_delete", args=[entity_rule.pk])
        )
        assert resp.status_code == 204
        assert auth_client(viewer_user).get(ENTITIES).status_code == 403

    def test_delete_missing(self, auth_client, admin_user):
        resp = auth_client(admin_user).delete(
            reverse("access_rule_delete", args=[999999])
        )
        assert resp.status_code == 404
