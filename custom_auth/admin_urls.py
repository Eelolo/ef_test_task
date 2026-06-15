from django.urls import path

from custom_auth.views import AccessRuleDeleteView, AccessRuleListCreateView

urlpatterns = [
    path(
        "permissions",
        AccessRuleListCreateView.as_view(),
        name="access_rule_list_create",
    ),
    path(
        "permissions/<int:pk>",
        AccessRuleDeleteView.as_view(),
        name="access_rule_delete",
    ),
]
