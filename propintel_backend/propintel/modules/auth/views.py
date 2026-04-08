"""
modules/auth/views.py
"""
from __future__ import annotations

import logging

from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.views import APIView

from core.utils import success_response, error_response

User = get_user_model()
logger = logging.getLogger("propintel.auth")


class RegisterView(APIView):
    """POST /api/v1/auth/register/ — create a new user account."""
    permission_classes = [AllowAny]

    def post(self, request: Request):
        data     = request.data
        username = data.get("username", "").strip()
        email    = data.get("email", "").strip()
        password = data.get("password", "")

        if not username or not password:
            return error_response(
                "username and password are required.",
                http_status=status.HTTP_400_BAD_REQUEST,
            )

        if User.objects.filter(username=username).exists():
            return error_response(
                f"Username '{username}' is already taken.",
                http_status=status.HTTP_409_CONFLICT,
            )

        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
        )
        logger.info("New user registered: %s", username)

        return success_response(
            message="Account created successfully.",
            data={"id": user.id, "username": user.username, "email": user.email},
            http_status=status.HTTP_201_CREATED,
        )


class MeView(APIView):
    """GET /api/v1/auth/me/ — return the authenticated user's profile."""
    permission_classes = [IsAuthenticated]

    def get(self, request: Request):
        user = request.user
        return success_response(
            message="User profile.",
            data={
                "id":        user.id,
                "username":  user.username,
                "email":     user.email,
                "is_staff":  user.is_staff,
                "is_active": user.is_active,
            },
        )
