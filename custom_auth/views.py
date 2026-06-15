from drf_spectacular.utils import OpenApiExample, OpenApiResponse, extend_schema
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from custom_auth.models import AccessRule
from custom_auth.permissions import IsAdmin, IsAuthenticated
from custom_auth.serializers import (
    AccessRuleSerializer,
    ChangePasswordSerializer,
    LoginSerializer,
    ProfileSerializer,
    RefreshSerializer,
    RegisterSerializer,
)
from custom_auth.services import token_service
from user.models import User


class RegisterView(APIView):
    permission_classes = []

    @extend_schema(
        tags=["Auth"],
        summary="Регистрация",
        description="Создаёт пользователя по email и паролю с подтверждением. "
        "Роль по умолчанию - viewer.",
        request=RegisterSerializer,
        responses={201: OpenApiResponse(description="Пользователь создан")},
        examples=[
            OpenApiExample(
                "Регистрация",
                value={
                    "email": "new@example.com",
                    "first_name": "Иван",
                    "middle_name": "Иванович",
                    "last_name": "Иванов",
                    "password": "Str0ng!Pass9",
                    "password_confirm": "Str0ng!Pass9",
                },
                request_only=True,
            )
        ],
    )
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(
            {"message": "User registered successfully"}, status=status.HTTP_201_CREATED
        )


class LoginView(APIView):
    permission_classes = []

    @extend_schema(
        tags=["Auth"],
        summary="Вход",
        description="Аутентификация по email и паролю. "
        "Возвращает подписанные access/refresh токены.",
        request=LoginSerializer,
        responses={
            200: OpenApiResponse(description="Пара токенов"),
            401: OpenApiResponse(description="Неверные учётные данные"),
        },
        examples=[
            OpenApiExample(
                "Вход",
                value={"email": "viewer@example.com", "password": "viewer_password"},
                request_only=True,
            )
        ],
    )
    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            user = User.objects.get(email=serializer.validated_data["email"])
        except User.DoesNotExist:
            user = None

        if user is None or not user.check_password(
            serializer.validated_data["password"]
        ):
            return Response(
                {"detail": "Invalid email or password"},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        return Response(
            token_service.generate_token_pair(user), status=status.HTTP_200_OK
        )


class RefreshView(APIView):
    permission_classes = []

    @extend_schema(
        tags=["Auth"],
        summary="Обновление токенов",
        description="Меняет refresh-токен на новую пару токенов.",
        request=RefreshSerializer,
        responses={
            200: OpenApiResponse(description="Новая пара токенов"),
            401: OpenApiResponse(description="Токен невалиден или истёк"),
        },
        examples=[
            OpenApiExample(
                "Refresh",
                value={"refresh": "<refresh-токен>"},
                request_only=True,
            )
        ],
    )
    def post(self, request):
        serializer = RefreshSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        new_tokens = token_service.refresh_session(serializer.validated_data["refresh"])
        if not new_tokens:
            return Response(
                {"detail": "Token is invalid or expired"},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        return Response(new_tokens, status=status.HTTP_200_OK)


class LogoutView(APIView):
    @extend_schema(
        tags=["Auth"],
        summary="Выход",
        description="Завершает текущую сессию (отзывает токен).",
        request=None,
        responses={200: OpenApiResponse(description="Сессия завершена")},
    )
    def post(self, request):
        token_service.revoke_token(request.auth, request.user)
        return Response(
            {"message": "Successfully logged out, session terminated"},
            status=status.HTTP_200_OK,
        )


class ProfileView(APIView):
    @extend_schema(
        tags=["Profile"],
        summary="Получить свой профиль",
        responses=ProfileSerializer,
    )
    def get(self, request):
        return Response(ProfileSerializer(request.user).data, status=status.HTTP_200_OK)

    @extend_schema(
        tags=["Profile"],
        summary="Обновить профиль",
        description="Редактирование ФИО и email. Поля role и id - только для чтения.",
        request=ProfileSerializer,
        responses=ProfileSerializer,
        examples=[
            OpenApiExample(
                "Обновление",
                value={"first_name": "Пётр", "email": "new@example.com"},
                request_only=True,
            )
        ],
    )
    def patch(self, request):
        serializer = ProfileSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_200_OK)


class ChangePasswordView(APIView):
    @extend_schema(
        tags=["Profile"],
        summary="Смена пароля",
        description="Меняет пароль с проверкой текущего. Остальные сессии отзываются.",
        request=ChangePasswordSerializer,
        responses={
            200: OpenApiResponse(description="Пароль изменён"),
            400: OpenApiResponse(
                description="Неверный текущий пароль / ошибка валидации"
            ),
        },
        examples=[
            OpenApiExample(
                "Смена пароля",
                value={
                    "old_password": "viewer_password",
                    "new_password": "NewStr0ng!9",
                    "new_password_confirm": "NewStr0ng!9",
                },
                request_only=True,
            )
        ],
    )
    def post(self, request):
        serializer = ChangePasswordSerializer(
            data=request.data, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()

        token_service.revoke_others(request.user, request.auth)
        return Response(
            {"message": "Password changed successfully."}, status=status.HTTP_200_OK
        )


class UserSelfDeleteView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        tags=["Profile"],
        summary="Удалить свой аккаунт",
        description="Мягкое удаление (is_active=False), все сессии отзываются.",
        request=None,
        responses={200: OpenApiResponse(description="Аккаунт деактивирован")},
    )
    def post(self, request):
        user = request.user
        user.soft_delete()
        token_service.revoke_all(user)
        return Response(
            {"message": "Account deleted. All sessions revoked."},
            status=status.HTTP_200_OK,
        )


class AccessRuleListCreateView(APIView):
    permission_classes = [IsAdmin]

    @extend_schema(
        tags=["Access rules (admin)"],
        summary="Список правил доступа",
        responses=AccessRuleSerializer(many=True),
    )
    def get(self, request):
        rules = AccessRule.objects.select_related("role").all()
        return Response(
            AccessRuleSerializer(rules, many=True).data, status=status.HTTP_200_OK
        )

    @extend_schema(
        tags=["Access rules (admin)"],
        summary="Создать правило доступа",
        description="Выдаёт роли право выполнять action над resource.",
        request=AccessRuleSerializer,
        responses={
            201: AccessRuleSerializer,
            400: OpenApiResponse(description="Дубликат правила"),
        },
        examples=[
            OpenApiExample(
                "Правило",
                value={"role": 2, "resource": "entity", "action": "read"},
                request_only=True,
            )
        ],
    )
    def post(self, request):
        serializer = AccessRuleSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class AccessRuleDeleteView(APIView):
    permission_classes = [IsAdmin]

    @extend_schema(
        tags=["Access rules (admin)"],
        summary="Удалить правило доступа",
        responses={
            204: OpenApiResponse(description="Удалено"),
            404: OpenApiResponse(description="Правило не найдено"),
        },
    )
    def delete(self, request, pk):
        try:
            rule = AccessRule.objects.get(pk=pk)
        except AccessRule.DoesNotExist:
            return Response(
                {"detail": "Rule not found."}, status=status.HTTP_404_NOT_FOUND
            )
        rule.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
