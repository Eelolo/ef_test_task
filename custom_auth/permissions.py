from rest_framework.permissions import BasePermission

from custom_auth.models import AccessRule


class IsAuthenticated(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated)


class IsAdmin(BasePermission):
    def has_permission(self, request, view):
        user = request.user
        if not (user and user.is_authenticated):
            return False
        if user.is_superuser:
            return True
        return bool(user.role and user.role.name == "admin")


class HasResourcePermission(BasePermission):
    def has_permission(self, request, view):
        user = request.user
        if not (user and user.is_authenticated):
            return False
        if user.is_superuser or (user.role and user.role.name == "admin"):
            return True
        if not user.role:
            return False
        resource = getattr(view, "required_resource", None)
        action = getattr(view, "required_action", None)
        if not resource or not action:
            return False
        return AccessRule.objects.filter(
            role=user.role, resource=resource, action=action
        ).exists()
