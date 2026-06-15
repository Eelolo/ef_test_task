from drf_spectacular.extensions import OpenApiAuthenticationExtension


class CustomAuthenticationScheme(OpenApiAuthenticationExtension):
    target_class = "custom_auth.services.CustomAuthentication"
    name = "BearerAuth"

    def get_security_definition(self, auto_schema):
        return {"type": "http", "scheme": "bearer"}
