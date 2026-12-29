// ──────────────────────────────────────────────────────────────────────────────
// schema.cypher — Project Rhizome Neo4j 5.20 Community schema
//
// Apply against a running database (Neo4j does not auto-run this file):
//   cat schema.cypher | docker exec -i rhizome-neo4j cypher-shell -u neo4j -p rhizome-secret
//
// Or via Neo4j Browser at http://127.0.0.1:7474
//
// Community edition supports uniqueness constraints and the indexes below.
// Property-existence, node-key, and property-type constraints require Enterprise
// and are intentionally omitted.
//
// source_hash is optional. The API computes it when raw_quote or provenance is
// present, and seed nodes may omit both fields.
// ──────────────────────────────────────────────────────────────────────────────

// ── Constraints ───────────────────────────────────────────────────────────────

// Each Idea node must have a unique ID
CREATE CONSTRAINT idea_id_unique IF NOT EXISTS
  FOR (i:Idea) REQUIRE i.id IS UNIQUE;

// ── Standard Indexes ──────────────────────────────────────────────────────────

// Year index for fast time-lapse snapshot queries
CREATE INDEX idea_year IF NOT EXISTS
  FOR (i:Idea) ON (i.year);

// Tier index for credibility filtering
CREATE INDEX idea_tier IF NOT EXISTS
  FOR (i:Idea) ON (i.tier);

// Method flavor index for Axiomatic / Phenomenological filtering
CREATE INDEX idea_method_flavor IF NOT EXISTS
  FOR (i:Idea) ON (i.method_flavor);

// Storage writes generic :EDGE relationships with a type property.
CREATE INDEX edge_timestamp IF NOT EXISTS
  FOR ()-[r:EDGE]-()
  ON (r.timestamp);

CREATE INDEX edge_type IF NOT EXISTS
  FOR ()-[r:EDGE]-()
  ON (r.type);

// ── Full-text index ───────────────────────────────────────────────────────────
// Keyword search across title, summary, and raw_quote.

CREATE FULLTEXT INDEX idea_text_search IF NOT EXISTS
  FOR (i:Idea) ON EACH [i.title, i.summary, i.raw_quote];

// ── Vector index (reserved) ───────────────────────────────────────────────────
// Current storage does not write i.embedding. This index is reserved for a
// later discovery pass and uses 384-dimensional cosine vectors.

CREATE VECTOR INDEX idea_embedding IF NOT EXISTS
  FOR (i:Idea) ON (i.embedding)
  OPTIONS {
    indexConfig: {
      `vector.dimensions`: 384,
      `vector.similarity_function`: 'cosine'
    }
  };
