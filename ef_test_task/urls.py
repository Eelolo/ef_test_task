from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/entities", include("entity.urls")),
    path("api/v1/users/", include("user.urls")),
    path("api/v1/auth/", include("custom_auth.urls")),
    path("api/v1/admin/", include("custom_auth.admin_urls")),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path(
        "api/docs/",
        SpectacularSwaggerView.as_view(url_name="schema"),
        name="swagger-ui",
    ),
]
