# Project Rhizome

**Experimental relational knowledge architecture for contested ideas, provenance and temporal dependencies.**

Pilot: Many-Worlds Interpretation (MWI). **Research status: experimental; no demonstrated general reasoning advantage.**

## Research status — December 12, 2026

Discovery I, an AI-led investigation of the MWI MVP at commit `5e9f2df415719815bd6335b3e4c5555616f5cd55`, reported rejection of its primary hypothesis.

| Experiment | Rhizome | Comparator |
|---|---:|---:|
| Classifier error detection (balanced accuracy) | 80.91% | 89.26% (most accurate reviewer) |
| Opposing argument retrieval | 46.56% | 70.05% (stance selector) |
| Rare objection recovery | 46.81% | 25.00% (uniform) |
| Rare supporting position recovery | 11.75% | 25.00% (uniform) |

The reported primary difference was −8.35 percentage points (paired 95% CI −8.56 to −8.15). A weighted table reproduced all 81,920 tested one-step selections. Traversal favored objections regardless of rarity. Reported defects include temporal leakage, insertion-order-dependent omission and a failing live Neo4j comprehension query.

These are reported Discovery I results, not a fresh independent replication. The study did not evaluate the separate Hubble tension benchmark, end-to-end LLM reasoning, human discovery or creative synthesis. It challenges the tested friction policy, not relational architectures in general. The research package is not included in this documentation change.

## Revised research direction

Separate disagreement, rarity, evidence quality, source independence and information gain. Investigate evidence auditing and meaningful multi-hop dependencies against strong information-equivalent table, symbolic and graph baselines. Preserve negative findings and retain components only where justified.

## Project Rhizome: Genesis (proposed)

A separate experimental laboratory for finite mathematical worlds with controlled observations, interventions and independently checkable ground truth. Begin with CPU-only deterministic experiments and no LLM; later compare pinned local models under matched conditions. Separate simulator, investigator and evaluator; freeze implementations before independently generated sealed evaluation. Network and file isolation must be enforced and verified, not merely requested in prompts. Pretraining contamination and synthetic benchmark bias remain residual risks.

Genesis is planned, not implemented or validated by this README. See [research roadmap](ROADMAP.md) and [research integrity](research/governance/RESEARCH_INTEGRITY.md).

## Original vision and scope

The [original vision](docs/ORIGINAL_VISION.md) preserves the constitutional principles, four-engine design and original pilot success criteria. These describe design intentions, not verified capabilities. The MWI application scope remains unchanged; isolated research outside the pilot does not expand production scope or waive its original criteria.

**Maintain texture. Do not flatten. Follow the evidence, not the architecture.**


## 🚀 Quickstart (Local Development)

**Step 1: Setup Environment**
```bash
cp .env.example .env
```

**Step 2: Install Dependencies**
```bash
python -m venv venv && source venv/bin/activate && pip install -r backend/requirements.txt
```

**Step 3: Start the Database**
```bash
docker compose up -d neo4j
```

**Step 4: Apply the Schema**
```bash
source .env && cat schema.cypher | docker exec -i rhizome-neo4j cypher-shell -u "$NEO4J_USER" -p "$NEO4J_PASSWORD"
```

**Step 5: Seed the Graph**
```bash
python scripts/seed_many_worlds.py
```

**Step 6: Launch the Engine**
```bash
uvicorn app.main:app --reload --app-dir backend --env-file .env
```

---


The quickstart is retained from the original README; it has not been revalidated in this documentation update.
