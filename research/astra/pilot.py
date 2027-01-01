"""Enumerate the exact discrete choices of the unchanged MWI serendipity walk."""

import csv
from collections import deque
from fractions import Fraction
from pathlib import Path
from unittest.mock import patch

from backend.app.storage import InMemoryGraphStore


def cited(node):
    return bool(node.raw_quote and node.provenance)


def reach(store, origin, radius):
    """Shortest path to a different cited endpoint, or None. Also count expansions."""
    queue = deque([(origin, 0)])
    seen = {origin}
    expansions = 0
    while queue:
        node, depth = queue.popleft()
        if node != origin and cited(store.nodes[node]):
            return depth, expansions
        if depth < radius:
            expansions += 1
            for edge in store.edges:
                if node in (edge.from_id, edge.to_id):
                    other = edge.to_id if edge.from_id == node else edge.from_id
                    if other not in seen:
                        queue.append((other, depth + 1))
                        seen.add(other)
    return None, expansions


class Branch(Exception):
    pass


def endpoints(store, origin, steps, uniform):
    # Replay a prefix of choices, then branch at the next call to random.choices.
    # Do not reimplement which edges are eligible or how a walk terminates.
    pending = [((), Fraction(1))]
    while pending:
        path, mass = pending.pop()
        actions = iter(path)

        def choose(edges, weights, k):
            if k != 1:
                raise ValueError("walk changed")
            index = next(actions, None)
            if index is None:
                odds = [Fraction(1 if uniform else str(w)) for w in weights]
                for i, weight in enumerate(odds):
                    pending.append((path + (i,), mass * weight / sum(odds)))
                raise Branch
            return [edges[index]]

        with patch("backend.app.storage.random.choices", choose):
            try:
                result = store.serendipity_walk(origin, steps)
            except Branch:
                continue
        yield result, mass


def evaluate():
    full = InMemoryGraphStore()
    for year in sorted({node.year for node in full.nodes.values()}):
        nodes, edges = full.snapshot(year)
        store = InMemoryGraphStore()
        store.nodes = {node.id: node for node in nodes}
        store.edges = edges
        if any(n.year > year for n in nodes) or any(
            e.timestamp > year or e.from_id not in store.nodes or e.to_id not in store.nodes for e in edges
        ):
            raise ValueError("future or dangling evidence")
        for node in nodes:
            for steps in (1, 2, 4):
                distance, expansions = reach(store, node.id, steps)
                for policy in ("original", "uniform"):
                    total = hits = crossing = score = length = 0
                    for result, mass in endpoints(store, node.id, steps, policy == "uniform"):
                        total += mass
                        if result:
                            other = store.nodes[result.neighbor_id]
                            hits += mass * (other.id != node.id and cited(other))
                            crossing += mass * (other.method_flavor != node.method_flavor)
                            score += mass * Fraction(str(result.discovery_score))
                            length += mass * result.path_length
                    if total != 1 or hits > int(distance is not None):
                        raise ValueError("invalid endpoint distribution")
                    yield dict(year=year, origin=node.id, steps=steps, policy=policy,
                               citation=str(hits), crossing=str(crossing), discovery=str(score),
                               mean_steps=str(length), bfs_hit=int(distance is not None),
                               bfs_distance=distance, bfs_expansions=expansions)


if __name__ == "__main__":
    rows = list(evaluate())
    with Path(__file__).with_name("pilot.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
