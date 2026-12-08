from django.urls import path
from . import api

urlpatterns = [
    path(
        "auth/check/",
        api.AuthCheck.as_view(),
        name="api_auth_check",
    ),
]