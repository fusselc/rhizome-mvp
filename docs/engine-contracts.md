# Engine Contracts

These contracts describe intended engine boundaries. Only the implemented subset below is available in this repository.

## Engine 1 — Ontological

**Intended ownership:** graph schema, nodes/edges, timestamps, snapshots.

**Implemented now**
- `POST /graph/nodes` and `GET /graph/nodes/{id}`
- `POST /graph/edges`
- `GET /graph/snapshot?year=`
- `GET /graph/nodes/{id}/neighborhood?year=`
- In-memory and optional Neo4j storage for `:Idea` / `:EDGE`

**Not a contract yet:** live Neo4j CI coverage, authenticated writes.

## Engine 2 — Curation & Integrity

**Intended ownership:** tiers, credibility model, review rules, `WEIGHTED_BY` transparency.

**Implemented now:** node `tier` and seeded `credibility_history`.

**Not implemented:** review workflows, stake weighting, withered-edge governance.

## Engine 3 — Traversal & UX

**Intended ownership:** progressive disclosure UI, guided paths, friction prompts.

**Implemented now:** Cytoscape snapshot UI, node inspector, year slider, and `GET /graph/comprehension/{id}`.

**Not implemented:** Layer 0 / Layer 1 / Layer 2 progressive disclosure as a finished traversal product.

## Engine 4 — Discovery & Justice

**Intended ownership:** resonance detection, resurrection signals, citation equity.

**Implemented now:** `GET /graph/zombies` and `GET /graph/serendipity/{id}` as experimental endpoints.

**Not implemented:** embedding search, citation-equity overlays, validated discovery claims.
