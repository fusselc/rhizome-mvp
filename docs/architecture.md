# Architecture

Project Rhizome is a research prototype for a time-aware knowledge graph. The current repository implements a local FastAPI service, an optional Neo4j backend, and a Cytoscape graph UI for the Many-Worlds Interpretation pilot.

This document describes the running system and the longer-term four-engine design. Unfinished engines are listed as planned work.

## Running system

```
Browser UI  →  FastAPI (/graph, /, /health)  →  InMemoryGraphStore
                                              ↘  Neo4jStorage (when NEO4J_URI is set)
```

- Default mode is in-memory and needs no database.
- Neo4j mode stores `:Idea` nodes and `:EDGE` relationships. Relationship type is a property on `:EDGE`.
- `schema.cypher` matches that Idea/EDGE model and uses Neo4j Community features: uniqueness on `Idea.id`, plus property, full-text, and reserved vector indexes.
- `source_hash` is computed when a node has `raw_quote` or `provenance`. Nodes may omit both fields.
- Startup applies `schema.cypher` when `NEO4J_URI` is set.
- The UI loads `/graph/snapshot` and can request comprehension, zombie-idea, and serendipity data.

`backend/app/routers/nodes.py` and `backend/app/routers/edges.py` are unused leftovers for a separate ConceptNode model. They are not mounted.

## Four-engine design

### Engine 1 — Ontological Engine

Implemented in prototype form: typed nodes and edges, timestamps, historical snapshots, and neighborhoods.

Still limited: live Neo4j integration tests are not in CI, and write endpoints have no authentication.

### Engine 2 — Curation & Integrity Engine

Partial: nodes carry a credibility tier and an append-only `credibility_history`. Stake-weighted governance, `WEIGHTED_BY` edges, pruning, and review workflows are not implemented.

### Engine 3 — Traversal & UX Engine

Partial: the Cytoscape UI can inspect nodes, move a year slider, and show experimental comprehension strings. Layer 0 / Layer 1 / Layer 2 progressive disclosure and guided pathfinding are not implemented.

### Engine 4 — Discovery & Justice Engine

Partial: experimental zombie-idea detection and a biased serendipity walk exist. Structural resonance search, citation-equity analysis, and stored embeddings are not implemented. The vector index in `schema.cypher` is reserved for later embedding storage.

## Local operating assumptions

Compose publishes Neo4j and the API on `127.0.0.1`. The default Neo4j password is a local development secret. Do not expose this prototype on a public interface.
