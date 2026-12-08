from rest_framework.permissions import (
    SAFE_METHODS,
    BasePermission,
    IsAuthenticated,
)
from rest_framework.response import Response
from rest_framework.views import APIView


class IsAdminOrReadOnly(BasePermission):
    """
    Anyone may read (GET, HEAD, OPTIONS). Writing requires a staff user.
    """

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True

        return bool(request.user and request.user.is_staff)


class AuthCheck(APIView):
    """
    GET: verify that the supplied API token belongs to an
    authenticated Django user.
    """

    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(
            {
                "authenticated": True,
                "user_id": request.user.pk,
                "username": request.user.get_username(),
                "is_staff": request.user.is_staff,
                "is_superuser": request.user.is_superuser,
            }
        )
