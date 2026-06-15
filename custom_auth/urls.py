from django.urls import path

from custom_auth.views import (
    ChangePasswordView,
    LoginView,
    LogoutView,
    ProfileView,
    RefreshView,
    RegisterView,
    UserSelfDeleteView,
)

urlpatterns = [
    path("register", RegisterView.as_view(), name="register"),
    path("login", LoginView.as_view(), name="login"),
    path("logout", LogoutView.as_view(), name="logout"),
    path("refresh", RefreshView.as_view(), name="refresh"),
    path("profile", ProfileView.as_view(), name="profile"),
    path("profile/delete", UserSelfDeleteView.as_view(), name="user_self_delete"),
    path("password", ChangePasswordView.as_view(), name="change_password"),
]
