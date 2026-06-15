from rest_framework import serializers

from user.models import Role


class ChangeRoleSerializer(serializers.Serializer):
    role = serializers.SlugRelatedField(slug_field="name", queryset=Role.objects.all())
