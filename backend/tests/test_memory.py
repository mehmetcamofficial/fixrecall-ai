def create_asset(client):
    response = client.post("/api/v1/assets", json={"asset_type": "Laptop", "brand": "Framework", "model": "13"})
    assert response.status_code == 201
    return response.json()


def test_asset_changes_create_memory_timeline(client) -> None:
    asset = create_asset(client)
    response = client.patch(f"/api/v1/assets/{asset['id']}", json={"notes": "Battery replaced"})
    assert response.status_code == 200

    memory = client.get(f"/api/v1/assets/{asset['id']}/memory")
    assert memory.status_code == 200
    assert [item["title"] for item in memory.json()] == ["Asset updated", "Asset added"]
    assert memory.json()[0]["metadata"]["changed_fields"] == ["notes"]

    timeline = client.get(f"/api/v1/assets/{asset['id']}/timeline")
    assert timeline.status_code == 200
    assert [item["title"] for item in timeline.json()] == ["Asset added", "Asset updated"]


def test_semantic_memory_search(client) -> None:
    asset = create_asset(client)
    response = client.post("/api/v1/memory/search", json={"query": "Framework Laptop added", "asset_id": asset["id"], "limit": 5})
    assert response.status_code == 200
    assert response.json()[0]["memory"]["title"] == "Asset added"
    assert response.json()[0]["similarity"] > 0


def test_memory_search_rejects_wrong_embedding_size(client) -> None:
    response = client.post("/api/v1/memory/search", json={"query": "battery", "embedding": [0.1]})
    assert response.status_code == 422


def test_memory_routes_scope_to_existing_asset(client) -> None:
    missing = "00000000-0000-4000-8000-000000000099"
    assert client.get(f"/api/v1/assets/{missing}/memory").status_code == 404
    assert client.post("/api/v1/memory/search", json={"query": "battery", "asset_id": missing}).status_code == 404
