import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from .routers.graph import router as graph_router

# Configure logging for schema application
logger = logging.getLogger(__name__)

# Paths relative to the project root (3 dirs above backend/app/main.py)
_PROJECT_ROOT = Path(__file__).parent.parent.parent
_TEMPLATES_DIR = _PROJECT_ROOT / "frontend" / "templates"
_STATIC_DIR = _PROJECT_ROOT / "frontend" / "static"
_SCHEMA_PATH = _PROJECT_ROOT / "schema.cypher"

templates = Jinja2Templates(directory=str(_TEMPLATES_DIR))


def schema_statements(schema_text: str) -> list[str]:
    """Split schema.cypher into executable statements, dropping // comments."""
    statements: list[str] = []
    buf: list[str] = []
    for line in schema_text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("//"):
            continue
        buf.append(line)
        if stripped.endswith(";"):
            statement = "\n".join(buf).strip().rstrip(";").strip()
            if statement:
                statements.append(statement)
            buf = []
    leftover = "\n".join(buf).strip()
    if leftover:
        statements.append(leftover)
    return statements


async def _apply_neo4j_schema() -> None:
    """
    Apply schema.cypher on startup when NEO4J_URI is configured.

    Skips silently in in-memory mode (no NEO4J_URI). Logs success or failure
    for each statement so a single failure does not crash server startup.
    """
    neo4j_uri = os.getenv("NEO4J_URI")

    if not neo4j_uri:
        logger.info("In-memory mode: Neo4j not configured. Skipping schema.")
        return

    try:
        from neo4j import AsyncGraphDatabase
    except ImportError:
        logger.warning(
            "NEO4J_URI is set, but neo4j package is not installed. "
            "Run: pip install neo4j>=5.20"
        )
        return

    if not _SCHEMA_PATH.exists():
        logger.error("schema.cypher not found at %s. Skipping schema.", _SCHEMA_PATH)
        return

    neo4j_user = os.getenv("NEO4J_USER", "neo4j")
    neo4j_password = os.getenv("NEO4J_PASSWORD", "rhizome-secret")
    statements = schema_statements(_SCHEMA_PATH.read_text(encoding="utf-8"))

    logger.info("Applying Neo4j schema from %s at %s", _SCHEMA_PATH, neo4j_uri)

    driver = None
    try:
        driver = AsyncGraphDatabase.driver(neo4j_uri, auth=(neo4j_user, neo4j_password))

        async with driver.session() as session:
            for statement in statements:
                preview = " ".join(statement.split())[:80]
                try:
                    await session.run(statement)
                    logger.info("Applied schema statement: %s", preview)
                except Exception as exc:
                    logger.error(
                        "Failed to apply schema statement '%s': %s. "
                        "Continuing server startup anyway.",
                        preview,
                        exc,
                    )

    except Exception as exc:
        logger.error(
            "Failed to connect to Neo4j for schema initialization: %s. "
            "Continuing server startup anyway.",
            exc,
        )

    finally:
        if driver:
            await driver.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    FastAPI lifespan context manager.

    On startup: Apply schema.cypher if Neo4j is configured.
    On shutdown: Clean up resources.
    """
    await _apply_neo4j_schema()
    yield
    logger.info("Server shutting down.")


app = FastAPI(
    title="Project Rhizome — Knowledge Discovery Engine",
    lifespan=lifespan,
)
# Live graph API: Idea nodes and EDGE relationships under /graph.
# routers/nodes.py and routers/edges.py implement a separate unused ConceptNode
# API and are intentionally not mounted.
app.include_router(graph_router)

if _STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(_STATIC_DIR)), name="static")


@app.get("/", response_class=HTMLResponse)
async def serve_index(request: Request) -> HTMLResponse:
    """Serve the 3-panel Cytoscape.js UI."""
    return templates.TemplateResponse(request, "index.html")


@app.get("/health")
def health():
    return {"status": "ok"}
