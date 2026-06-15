from django.urls import path

from entity.views import MockEntityListView

urlpatterns = [
    path("", MockEntityListView.as_view(), name="mock_entities_list"),
]
