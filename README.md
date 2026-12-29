# Project Rhizome

[![Backend CI](https://github.com/fusselc/rhizome-mvp/actions/workflows/backend-ci.yml/badge.svg)](https://github.com/fusselc/rhizome-mvp/actions/workflows/backend-ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

**Research prototype for time-aware evidence exploration and auditing.**

Rhizome models claims, sources, disagreements and intellectual lineage as a graph rather than reducing them to a single answer. The original pilot is the Many-Worlds Interpretation of quantum mechanics.

## Try the local prototype

Requires Python 3.11. The default in-memory mode runs without a database or model API:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements.txt
uvicorn app.main:app --app-dir backend
```

Open [the graph UI](http://127.0.0.1:8000/) or [interactive API docs](http://127.0.0.1:8000/docs). On Windows PowerShell, activate with `.venv\Scripts\Activate.ps1`. Do not set `NEO4J_URI` or create a database-enabled `.env` for the in-memory quickstart.

From the repository root:

```bash
python -m pytest -q backend/tests
```

Example: `GET /graph/nodes/everett1957/neighborhood?year=1957` retrieves the available historical neighborhood; a year before the center node exists returns 404. `GET /graph/snapshot?year=1957` returns the broader historical snapshot.

## Status and limitations

| Area | Current status |
| --- | --- |
| Graph API | Typed nodes/edges and a seeded pilot, historical snapshots and neighborhoods |
| Interface | Local Cytoscape graph UI |
| Experimental traversal | Comprehension strings, resurrection signals and biased walks |
| Neo4j | Optional Community backend; mocked unit tests are not live database validation |
| Evidence auditing | Research direction; time correctness, provenance and reproducibility must be validated |
| Governance, generalized discovery and comparative research | Proposed capabilities, not validated production features |

This is not an independently validated inference engine. No claim of improved reasoning, reliable discovery, or benchmark superiority is made here. See [architecture](docs/architecture.md) and [engine contracts](docs/engine-contracts.md) for the project's longer-term design.

## Optional Neo4j development

Run these commands from the repository root, with the same virtualenv used above.

Neo4j Community is the Compose image. Ports 7474 and 7687 are published on `127.0.0.1` only. The default password in `.env.example` is a local development secret. Write endpoints are unauthenticated, so keep this stack on a local machine.

**Step 1: Setup Environment**
```bash
cp .env.example .env
```

**Step 2: Install Dependencies**
```bash
python -m pip install -r backend/requirements.txt
```

**Step 3: Start the Database**
```bash
docker compose up -d neo4j
```

**Step 4: Apply the Schema**

Compose does not auto-run `schema.cypher`. Apply the Community-compatible Idea schema after Neo4j is healthy:

```bash
set -a && source .env && set +a
cat schema.cypher | docker exec -i rhizome-neo4j cypher-shell -u "$NEO4J_USER" -p "$NEO4J_PASSWORD"
```

The API also applies `schema.cypher` on startup when `NEO4J_URI` is set.

**Step 5: Seed the Graph**
```bash
python scripts/seed_many_worlds.py
```

**Step 6: Launch the Engine**
```bash
uvicorn app.main:app --reload --app-dir backend --env-file .env
```

To start Neo4j and the API together in Docker:

```bash
docker compose up --build
```

That publishes the UI on http://127.0.0.1:8000/.

---

## Strategic Mandate

Project Rhizome is an epistemological intervention against information flattening.

Most modern knowledge systems optimize for fast consensus: smooth summaries, compressed narratives, and “best answer” retrieval. This hides the actual process of knowledge formation—debate, methodological conflict, historical reversals, and unresolved tensions.

Rhizome is built to do the opposite.

It models knowledge as a **living, contested network** rather than a finished hierarchy.  
The goal is not passive consumption, but active cultivation: users become **gardeners** of ideas, exploring how concepts emerge, clash, decay, and return.

---

## Constitutional Principles (Non-Negotiable)

1. **Knowledge as a Network, Not a Tree**  
   Favor cycles and multi-parent structures over rigid taxonomies.

2. **Conflict as Data**  
   Disagreement is first-class structure, not noise to be removed.

3. **Context is Queen**  
   Every node carries methodological provenance and epistemic flavor.

4. **Serendipity as the Metric**  
   Optimize for reframing and non-obvious conceptual neighbors.

5. **Time is Texture**  
   Preserve birth, decay, dismissal, and resurgence through temporal versioning.

6. **User as Gardener**  
   Humans participate in curation through transparent, accountable interventions.

7. **Depth Over Breadth**  
   A deeply mapped pilot domain beats shallow global coverage.

---

## Research Architecture: Four Engines (design and roadmap)

### Engine 1 — Ontological Engine
Graph foundation with typed nodes/edges for:
- intellectual development (`PROPOSES`, `REFINES`, `EXTENDS`)
- critique (`CONTESTS`, `REFUTES`, `CRITIQUES`)
- temporal dynamics (`RESURRECTS`, `ABANDONS`, `SUPERSEDES`)
- lateral discovery (`RESONATES_WITH`)
- governance transparency (`WEIGHTED_BY`)

Includes edge-level timestamps and historical snapshots.

### Engine 2 — Curation & Integrity Engine
Stake-weighted governance with tiered source confidence:
- Tier 1: Bedrock
- Tier 2: Commentary
- Tier 3: Fringe

Supports pruning, grafting, community anchors, and visible weighting logic.

### Engine 3 — Traversal & UX Engine
Progressive disclosure:
- Layer 0: Consensus frame with explicit contestation
- Layer 1: Lineage + methodology + temporal context
- Layer 2: Full rhizomatic texture

Pathfinding uses methodology friction to make conceptual boundary-crossing explicit.

### Engine 4 — Discovery & Justice Engine
Pattern-mining for hidden structure:
- structural resonance across domains
- “dead ends that weren’t” resurrection signals
- citation equity and under-recognition analysis

---

## Pilot Guardrail (Strict Scope Lock)

**This repository is locked to the Many-Worlds Interpretation (MWI) pilot domain.**

No expansion beyond Quantum Mechanics until the pilot satisfies success criteria:

- 100 users pass the 15-minute reframing test
- 20+ users report genuinely non-obvious discoveries
- 60% reframing rate is reached

If these metrics are not met, scope expansion is prohibited.

---

## Definition of Success

Rhizome is successful only if users can quickly move from “answer retrieval” to **epistemic reframing**—understanding not just *what* ideas are, but *how* and *why* they became accepted, rejected, or revived.

**Maintain texture. Do not flatten.**

---

## Original Technical Direction (historical design)

- **Graph DB:** Neo4j or ArangoDB
- **API Layer:** Python (FastAPI) or TypeScript (Node)
- **Frontend:** Progressive disclosure graph interface
- **ML Components:** Methodology embeddings, resonance detection, resurrection classifier
- **Governance:** Versioned, auditable contribution workflows with transparent weighting

---

## Repository Status

Early-stage research prototype. See the status matrix above for implemented and planned functionality.

Already present in this repository: MWI seed data, a typed Idea graph, historical snapshot and neighborhood queries, and a local Cytoscape inspector. Layer 0 / Layer 1 progressive disclosure, live Neo4j CI, and the remaining curation and discovery engines are unfinished.
