# Backend

FastAPI backend for the Project Rhizome prototype.

## What is implemented

- Typed Idea nodes and edges for the Many-Worlds Interpretation pilot
- In-memory storage by default
- Optional Neo4j storage when `NEO4J_URI` is set
- Historical snapshots and neighborhoods
- Experimental comprehension, zombie-idea, and serendipity endpoints

The live HTTP API is mounted under `/graph`. `app/routers/nodes.py` and `app/routers/edges.py` contain an unused ConceptNode ingestion API and are not registered.

Neo4j unit tests mock the driver. They are not a live database integration test.

## Run locally

From the repository root:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements.txt
uvicorn app.main:app --app-dir backend
```

On Windows PowerShell, activate with `.venv\Scripts\Activate.ps1`.

Open http://127.0.0.1:8000/ for the graph UI or http://127.0.0.1:8000/docs for the API.

Do not set `NEO4J_URI` for the in-memory path.

## Tests

From the repository root:

```bash
python -m pytest -q backend/tests
```

## Optional Neo4j

See the root [README](../README.md#optional-neo4j-development). Neo4j Community is the Compose image. Apply `schema.cypher` after the database is healthy; Compose does not auto-run that file.

Write endpoints are unauthenticated. Keep Neo4j and the API on localhost.
