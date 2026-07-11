from fastapi.testclient import TestClient


def test_health(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_create_asset(client: TestClient) -> None:
    response = client.post("/api/v1/assets", json={"asset_type": "Laptop", "brand": "Framework", "model": "13", "currency": "USD"})
    assert response.status_code == 201
    assert response.json()["brand"] == "Framework"


def test_retrieve_asset(client: TestClient) -> None:
    created = client.post("/api/v1/assets", json={"asset_type": "Appliance", "brand": "Miele", "model": "W1"}).json()
    response = client.get(f"/api/v1/assets/{created['id']}")
    assert response.status_code == 200
    assert response.json()["model"] == "W1"


def test_missing_asset(client: TestClient) -> None:
    response = client.get("/api/v1/assets/00000000-0000-4000-8000-000000000099")
    assert response.status_code == 404
