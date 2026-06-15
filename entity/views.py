from drf_spectacular.utils import OpenApiExample, OpenApiResponse, extend_schema
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from custom_auth.permissions import HasResourcePermission
from entity.constants import MOCK_ENTITIES


class MockEntityListView(APIView):
    permission_classes = [HasResourcePermission]
    required_resource = "entity"
    required_action = "read"

    @extend_schema(
        tags=["Resources"],
        summary="Список объектов (mock)",
        description="Демонстрационные бизнес-объекты. Требуется право entity:read.",
        responses={
            200: OpenApiResponse(description="Список объектов"),
            403: OpenApiResponse(description="Нет права entity:read"),
        },
        examples=[
            OpenApiExample(
                "Объекты",
                value=[{"id": 101, "name": "Entity 1"}],
                response_only=True,
            )
        ],
    )
    def get(self, request):
        return Response(MOCK_ENTITIES, status=status.HTTP_200_OK)
