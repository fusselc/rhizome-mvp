"""Consistency checks for setup files, schema, and the mounted API."""
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app, schema_statements

REPO_ROOT = Path(__file__).resolve().parents[2]
client = TestClient(app)

ENTERPRISE_ONLY_MARKERS = (
    "IS NOT NULL",
    "IS NODE KEY",
    "IS ::",
)


def test_schema_targets_idea_storage_and_community_constraints():
    schema = (REPO_ROOT / "schema.cypher").read_text(encoding="utf-8")
    statements = schema_statements(schema)
    joined = "\n".join(statements)

    assert "FOR (i:Idea) REQUIRE i.id IS UNIQUE" in joined
    assert ":EDGE" in joined
    for marker in ENTERPRISE_ONLY_MARKERS:
        assert marker not in joined
    assert "source_hash IS NOT NULL" not in schema
    assert "KnowledgeVector" not in schema
    assert "ConceptNode" not in schema


def test_schema_statements_skip_comments():
    statements = schema_statements(
        "// comment\nCREATE CONSTRAINT idea_id_unique IF NOT EXISTS\n"
        "  FOR (i:Idea) REQUIRE i.id IS UNIQUE;\n"
    )
    assert statements == [
        "CREATE CONSTRAINT idea_id_unique IF NOT EXISTS\n  FOR (i:Idea) REQUIRE i.id IS UNIQUE"
    ]


def test_startup_schema_file_exists_and_main_does_not_use_legacy_labels():
    main_py = (REPO_ROOT / "backend" / "app" / "main.py").read_text(encoding="utf-8")
    assert (REPO_ROOT / "schema.cypher").exists()
    assert "schema.cypher" in main_py
    for marker in (
        "KnowledgeVector",
        "CompressedChunk",
        "VectorEmbedding",
        "IS NODE KEY",
        "IS NOT NULL",
        "IS ::",
    ):
        assert marker not in main_py


def test_compose_uses_existing_dockerfile_and_localhost_ports():
    compose = (REPO_ROOT / "docker-compose.yml").read_text(encoding="utf-8")
    dockerfile = REPO_ROOT / "backend" / "Dockerfile"
    assert dockerfile.exists()
    assert "dockerfile: backend/Dockerfile" in compose
    assert "127.0.0.1:7474:7474" in compose
    assert "127.0.0.1:7687:7687" in compose
    assert "127.0.0.1:8000:8000" in compose
    assert '"7474:7474"' not in compose
    assert '"7687:7687"' not in compose


def test_root_requirements_include_backend_requirements():
    root = (REPO_ROOT / "requirements.txt").read_text(encoding="utf-8")
    backend = (REPO_ROOT / "backend" / "requirements.txt").read_text(encoding="utf-8")
    assert "-r backend/requirements.txt" in root
    assert "fastapi" in backend
    assert "pytest" in backend


def test_graph_router_is_mounted_and_concept_node_routers_are_not():
    snapshot = client.get("/graph/snapshot", params={"year": 1957})
    assert snapshot.status_code == 200

    unused_nodes = client.post("/api/nodes/", json={
        "namespace": "pilot",
        "conceptId": "x",
        "name": "Unused",
    })
    unused_edges = client.post("/api/edges/", json={
        "source_namespace": "pilot",
        "source_id": "x",
        "target_namespace": "pilot",
        "target_id": "y",
        "type": "REL",
    })
    assert unused_nodes.status_code == 404
    assert unused_edges.status_code == 404


def test_docs_no_longer_claim_placeholder_or_missing_neo4j():
    backend_readme = (REPO_ROOT / "backend" / "README.md").read_text(encoding="utf-8")
    architecture = (REPO_ROOT / "docs" / "architecture.md").read_text(encoding="utf-8")
    contracts = (REPO_ROOT / "docs" / "engine-contracts.md").read_text(encoding="utf-8")
    frontend = (REPO_ROOT / "frontend" / "README.md").read_text(encoding="utf-8")
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")

    assert "no Neo4j yet" not in backend_readme
    assert "placeholder" not in architecture.lower()
    assert "placeholder" not in contracts.lower()
    assert "placeholder" not in frontend.lower()
    assert "Planned first milestone" not in readme
    assert "python -m pytest -q backend/tests" in readme
