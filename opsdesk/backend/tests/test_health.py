def test_health_check(client):
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["app"] == "OpsDesk"
    assert "version" in data
    assert "X-Correlation-ID" in response.headers
    assert "X-Process-Time-Ms" in response.headers


def test_api_v1_health(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["app"] == "OpsDesk"


def test_system_taxonomy(client):
    response = client.get("/api/v1/config/taxonomy")
    assert response.status_code == 200
    data = response.json()
    assert "refund" in data["intents"]
    assert "cancellation" in data["intents"]
    assert "urgent" in data["priorities"]
    assert "new" in data["statuses"]
    assert "requester" in data["roles"]
    assert data["tboh_pattern"] == r"^TBOH-\d{6}$"
