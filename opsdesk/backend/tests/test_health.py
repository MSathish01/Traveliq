"""
Test health check endpoint for deployment monitoring.
"""

from fastapi.testclient import TestClient


def test_health_check_root(client: TestClient):
    """
    Test health check at root path /health (no auth required).
    """
    response = client.get("/health")
    assert response.status_code == 200
    
    data = response.json()
    assert data["status"] == "ok"
    assert data["app"] == "OpsDesk"
    assert "version" in data
    assert "database" in data
    assert data["database"] in ["sqlite_wal", "postgresql"]


def test_health_check_api_v1(client: TestClient):
    """
    Test health check at API v1 path /api/v1/health (no auth required).
    """
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    
    data = response.json()
    assert data["status"] == "ok"
    assert data["app"] == "OpsDesk"


def test_health_check_no_auth_required(client: TestClient):
    """
    Verify health endpoint works without authentication headers.
    """
    # Explicitly do NOT include Authorization header
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_health_check_response_headers(client: TestClient):
    """
    Verify health endpoint includes correlation ID and process time headers.
    """
    response = client.get("/health")
    assert response.status_code == 200
    
    # Check middleware adds correlation, timing, and security headers
    assert "x-correlation-id" in response.headers
    assert "x-process-time-ms" in response.headers
    assert response.headers.get("x-content-type-options") == "nosniff"
    assert response.headers.get("x-frame-options") == "DENY"
    assert response.headers.get("referrer-policy") == "strict-origin-when-cross-origin"
    
    # Process time should be numeric
    process_time = float(response.headers["x-process-time-ms"])
    assert process_time >= 0


def test_system_taxonomy(client: TestClient):
    """
    Test system taxonomy endpoint returns configuration.
    """
    response = client.get("/api/v1/config/taxonomy")
    assert response.status_code == 200
    
    data = response.json()
    assert "intents" in data
    assert "themes" in data
    assert "priorities" in data
    assert "statuses" in data
    assert "roles" in data
    assert "tboh_pattern" in data
    
    # Verify expected values
    assert "refund" in data["intents"]
    assert "urgent" in data["priorities"]
    assert "new" in data["statuses"]
    assert "agent" in data["roles"]
