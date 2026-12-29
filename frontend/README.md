# Frontend

Local Cytoscape graph UI for the Many-Worlds Interpretation pilot.

FastAPI serves `templates/index.html` at `/` and static assets at `/static`. The page loads a historical snapshot from `/graph/snapshot`, lets you inspect a node, and can call the experimental comprehension, zombie-idea, and serendipity endpoints.

Layer 0 / Layer 1 / Layer 2 progressive disclosure is still a design goal. This UI is a prototype inspector for the current graph API, not a finished traversal product.

## Run

From the repository root, start the backend as described in the root README, then open http://127.0.0.1:8000/.
