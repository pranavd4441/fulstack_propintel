"""
tests/test_api.py

Integration tests for the ProcessView API endpoint.

Uses DRF's APIClient — requires Django test runner or pytest-django.
Run with: pytest tests/test_api.py -v
"""
import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework import status

User = get_user_model()


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def admin_user(db):
    return User.objects.create_superuser(
        username="admin_test",
        password="adminpass123",
        email="admin@test.com",
    )


@pytest.fixture
def regular_user(db):
    return User.objects.create_user(
        username="regular_test",
        password="userpass123",
    )


@pytest.fixture
def auth_client(api_client, regular_user):
    """APIClient authenticated as a regular user via JWT."""
    response = api_client.post(
        "/api/v1/auth/token/",
        {"username": "regular_test", "password": "userpass123"},
        format="json",
    )
    token = response.data["access"]
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    return api_client


@pytest.fixture
def admin_client(api_client, admin_user):
    """APIClient authenticated as admin via JWT."""
    response = api_client.post(
        "/api/v1/auth/token/",
        {"username": "admin_test", "password": "adminpass123"},
        format="json",
    )
    token = response.data["access"]
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    return api_client


# ─── Health check ─────────────────────────────────────────────────────────────

class TestHealthEndpoint:
    def test_health_returns_200_unauthenticated(self, api_client):
        response = api_client.get("/api/v1/health/")
        assert response.status_code == status.HTTP_200_OK
        assert response.data["status"] == "success"
        assert response.data["data"]["healthy"] is True


# ─── Auth endpoints ───────────────────────────────────────────────────────────

class TestAuthEndpoints:
    def test_register_creates_user(self, api_client, db):
        response = api_client.post(
            "/api/v1/auth/register/",
            {"username": "newuser", "password": "securepass99", "email": "new@test.com"},
            format="json",
        )
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data["data"]["username"] == "newuser"

    def test_register_duplicate_username_returns_409(self, api_client, regular_user):
        response = api_client.post(
            "/api/v1/auth/register/",
            {"username": "regular_test", "password": "pass"},
            format="json",
        )
        assert response.status_code == status.HTTP_409_CONFLICT

    def test_obtain_token(self, api_client, regular_user):
        response = api_client.post(
            "/api/v1/auth/token/",
            {"username": "regular_test", "password": "userpass123"},
            format="json",
        )
        assert response.status_code == status.HTTP_200_OK
        assert "access" in response.data
        assert "refresh" in response.data

    def test_me_returns_user_profile(self, auth_client):
        response = auth_client.get("/api/v1/auth/me/")
        assert response.status_code == status.HTTP_200_OK
        assert response.data["data"]["username"] == "regular_test"


# ─── Process endpoint ─────────────────────────────────────────────────────────

class TestProcessEndpoint:
    def test_unauthenticated_returns_401(self, api_client):
        response = api_client.post(
            "/api/v1/process/",
            {"module": "risk_engine", "action": "calculate", "params": {}},
            format="json",
        )
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_missing_module_returns_400(self, auth_client):
        response = auth_client.post(
            "/api/v1/process/",
            {"action": "calculate"},
            format="json",
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert response.data["status"] == "error"

    def test_missing_action_returns_400(self, auth_client):
        response = auth_client.post(
            "/api/v1/process/",
            {"module": "risk_engine"},
            format="json",
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST

    def test_unknown_module_returns_404(self, auth_client):
        response = auth_client.post(
            "/api/v1/process/",
            {"module": "does_not_exist", "action": "anything"},
            format="json",
        )
        assert response.status_code == status.HTTP_404_NOT_FOUND
        assert response.data["status"] == "error"

    def test_risk_engine_calculate_returns_success(self, auth_client):
        payload = {
            "module": "risk_engine",
            "action": "calculate",
            "params": {
                "owner_name": "Ramesh Patil",
                "encumbrance": False,
                "owners": ["Ramesh Patil"],
                "litigation_pending": False,
                "igr_record_available": True,
                "government_acquisition": False,
            },
        }
        response = auth_client.post("/api/v1/process/", payload, format="json")
        assert response.status_code == status.HTTP_200_OK
        assert response.data["status"] == "success"
        data = response.data["data"]
        assert "risk_score" in data
        assert "risk_level" in data
        assert data["risk_level"] == "LOW"

    def test_risk_engine_describe_rules(self, auth_client):
        response = auth_client.post(
            "/api/v1/process/",
            {"module": "risk_engine", "action": "describe_rules"},
            format="json",
        )
        assert response.status_code == status.HTTP_200_OK
        assert "rules" in response.data["data"]

    def test_response_envelope_always_present(self, auth_client):
        """Every response must include status, message, data, errors."""
        response = auth_client.post(
            "/api/v1/process/",
            {"module": "risk_engine", "action": "calculate", "params": {}},
            format="json",
        )
        for key in ("status", "message", "data", "errors"):
            assert key in response.data, f"Envelope key '{key}' missing"

    def test_request_id_header_present(self, auth_client):
        response = auth_client.post(
            "/api/v1/process/",
            {"module": "risk_engine", "action": "calculate", "params": {}},
            format="json",
        )
        assert "X-Request-ID" in response


# ─── Registry endpoint ────────────────────────────────────────────────────────

class TestRegistryEndpoint:
    def test_registry_requires_admin(self, auth_client):
        response = auth_client.get("/api/v1/registry/")
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_registry_accessible_by_admin(self, admin_client):
        response = admin_client.get("/api/v1/registry/")
        assert response.status_code == status.HTTP_200_OK
        data = response.data["data"]
        assert "risk_engine" in data
        assert "scraper" in data
