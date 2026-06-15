import pytest
from django.urls import reverse

pytestmark = pytest.mark.django_db

ENTITIES = reverse("mock_entities_list")


class TestEntityAccess:
    def test_allowed_by_rule(self, auth_client, viewer_user, entity_rule):
        assert auth_client(viewer_user).get(ENTITIES).status_code == 200

    def test_forbidden_without_rule(self, auth_client, guest_user):
        assert auth_client(guest_user).get(ENTITIES).status_code == 403

    def test_unauthorized_for_anonymous(self, api):
        assert api.get(ENTITIES).status_code == 401
