from django.urls import path

from user.views import AdminUserDeleteView, ChangeRoleView, UserRestoreView

urlpatterns = [
    path("<int:pk>/role", ChangeRoleView.as_view(), name="change_role"),
    path("<int:pk>", AdminUserDeleteView.as_view(), name="user_delete"),
    path("<int:pk>/restore", UserRestoreView.as_view(), name="user_restore"),
]
