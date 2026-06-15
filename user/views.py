from drf_spectacular.utils import OpenApiExample, OpenApiResponse, extend_schema
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from custom_auth.permissions import IsAdmin
from custom_auth.services import token_service
from user.models import User
from user.serializers import ChangeRoleSerializer


class AdminUserDeleteView(APIView):
    permission_classes = [IsAdmin]

    @extend_schema(
        tags=["Users (admin)"],
        summary="Удалить пользователя",
        description="Мягкое удаление пользователя по id, все его сессии отзываются.",
        responses={
            200: OpenApiResponse(description="Пользователь деактивирован"),
            404: OpenApiResponse(description="Пользователь не найден"),
        },
    )
    def delete(self, request, pk):
        try:
            target_user = User.objects.get(pk=pk)
        except User.DoesNotExist:
            return Response(
                {"detail": "User not found or already deactivated."},
                status=status.HTTP_404_NOT_FOUND,
            )

        target_user.soft_delete()
        token_service.revoke_all(target_user)
        return Response(
            {"message": "User deactivated. All active sessions revoked."},
            status=status.HTTP_200_OK,
        )


class UserRestoreView(APIView):
    permission_classes = [IsAdmin]

    @extend_schema(
        tags=["Users (admin)"],
        summary="Восстановить пользователя",
        description="Снимает мягкое удаление (is_active=True).",
        request=None,
        responses={
            200: OpenApiResponse(description="Пользователь восстановлен"),
            400: OpenApiResponse(description="Пользователь уже активен"),
            404: OpenApiResponse(description="Пользователь не найден"),
        },
    )
    def post(self, request, pk):
        try:
            target_user = User.objects.all_with_deleted().get(pk=pk)
        except User.DoesNotExist:
            return Response(
                {"detail": "User not found."}, status=status.HTTP_404_NOT_FOUND
            )

        if target_user.is_active:
            return Response(
                {"detail": "User is already active."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        target_user.restore()
        return Response(
            {"message": "User has been successfully restored."},
            status=status.HTTP_200_OK,
        )


class ChangeRoleView(APIView):
    permission_classes = [IsAdmin]

    @extend_schema(
        tags=["Users (admin)"],
        summary="Сменить роль пользователя",
        description="Назначает пользователю существующую роль (по имени).",
        request=ChangeRoleSerializer,
        responses={
            200: OpenApiResponse(description="Роль обновлена"),
            400: OpenApiResponse(description="Неизвестная роль"),
            404: OpenApiResponse(description="Пользователь не найден"),
        },
        examples=[
            OpenApiExample("Смена роли", value={"role": "viewer"}, request_only=True)
        ],
    )
    def post(self, request, pk):
        serializer = ChangeRoleSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            target_user = User.objects.get(pk=pk)
        except User.DoesNotExist:
            return Response(
                {"detail": "User not found."}, status=status.HTTP_404_NOT_FOUND
            )

        target_user.role = serializer.validated_data["role"]
        target_user.save()
        return Response(
            {"message": f"User role updated to {target_user.role.name}"},
            status=status.HTTP_200_OK,
        )
