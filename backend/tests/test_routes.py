from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_create_node():
    payload = {
        "id": "test_node",
        "title": "Test Node",
        "year": 2026,
        "authors": ["Chris"],
        "summary": "Temporary test node",
        "tier": 2
    }
    response = client.post("/graph/nodes", json=payload)
    assert response.status_code == 201
    node_data = response.json()
    assert node_data["id"] == "test_node"
    assert node_data["tier"] == 2


def test_create_edge():
    # create nodes first
    response_a = client.post("/graph/nodes", json={
        "id": "edge_a",
        "title": "Edge A",
        "year": 2020,
        "authors": ["A"],
        "summary": "A",
        "tier": 2
    })
    assert response_a.status_code == 201

    response_b = client.post("/graph/nodes", json={
        "id": "edge_b",
        "title": "Edge B",
        "year": 2021,
        "authors": ["B"],
        "summary": "B",
        "tier": 2
    })
    assert response_b.status_code == 201

    response = client.post("/graph/edges", json={
        "type": "REFINES",
        "from_id": "edge_a",
        "to_id": "edge_b",
        "timestamp": 2021,
        "rationale": "Testing edge creation"
    })
    assert response.status_code == 201
    edge_data = response.json()
    assert edge_data["type"] == "REFINES"


def test_snapshot_filters_future_edges():
    # seeded edge everett1957 -> bohr_copenhagen timestamp=1957 should appear for year >= 1957
    response_1957 = client.get("/graph/nodes/everett1957/neighborhood", params={"year": 1957})
    assert response_1957.status_code == 200
    edges_1957 = response_1957.json()["edges"]
    assert any(e["timestamp"] == 1957 for e in edges_1957)

    # create a future edge from everett to qbism at 2099
    future_edge_response = client.post("/graph/edges", json={
        "type": "RESONATES_WITH",
        "from_id": "everett1957",
        "to_id": "qbism",
        "timestamp": 2099,
        "rationale": "Future-only edge"
    })
    assert future_edge_response.status_code == 201

    response_2025 = client.get("/graph/nodes/everett1957/neighborhood", params={"year": 2025})
    assert response_2025.status_code == 200
    edges_2025 = response_2025.json()["edges"]
    assert all(e["timestamp"] <= 2025 for e in edges_2025)
    assert not any(e["timestamp"] == 2099 for e in edges_2025)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_neighborhood_returns_404_before_node_birth():
    response = client.get("/graph/nodes/everett1957/neighborhood", params={"year": 1956})
    assert response.status_code == 404
