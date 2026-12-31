"""Flat table baseline: grouped vote counts over rows, and iterated joins for sources."""

from collections import Counter

from .common import MAX_FAULTS, Work, assemble, prefixes, run_laws, solve_last, trace_queries


def _search(families, rows, result, meter):
    """GROUP BY last parameter HAVING count >= rows - MAX_FAULTS, for each partial rule."""
    needed = len(rows) - MAX_FAULTS
    for family in families:
        for prefix in prefixes(family):
            votes = Counter()
            columns = []
            empty = 0
            for row in rows:
                meter.charge()
                values = solve_last(family, prefix, row)
                columns.append((row["id"], values))
                votes.update(values)
                empty += not values
                if empty > MAX_FAULTS:
                    break
            else:
                for last, count in votes.items():
                    if count >= needed:
                        misses = frozenset(rid for rid, values in columns if last not in values)
                        result.found[(family, prefix + (last,))] = misses


def _tracer(packet):
    """Join the link table onto itself until no new row appears."""
    links = {c["id"]: c["derived_from"] for c in packet["claims"]}

    def trace(cid, meter):
        frontier, seen, sources = [(cid, [cid])], {cid}, {}
        while frontier:
            joined = []
            for node, chain in frontier:
                for parent in links[node]:
                    meter.charge()
                    if parent in seen:
                        continue
                    seen.add(parent)
                    if parent in links:
                        joined.append((parent, chain + [parent]))
                    else:
                        sources[parent] = chain + [parent]
            frontier = joined
        return sources

    return trace


def solve(packet):
    work = Work(packet["limits"])
    results = run_laws(packet, sorted(law["id"] for law in packet["laws"]), _search, work.inference)
    return assemble(packet, results, trace_queries(packet, _tracer(packet), work.traversal), work)
