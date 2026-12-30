"""Flat table baseline: grouped vote counts over rows, and iterated joins for sources."""

from collections import Counter

from ..contract.families import families_for
from .common import MAX_FAULTS, assemble, prefixes, run_laws, solve_last


def _search(arity, rows, result, meter):
    """GROUP BY last parameter HAVING count >= rows - MAX_FAULTS, for each partial rule."""
    needed = len(rows) - MAX_FAULTS
    for family in families_for(arity):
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


def _trace(packet):
    """Join the link table onto itself until no new row appears."""
    links = {}
    for c in packet["claims"]:
        links.setdefault(c["id"], []).extend(c["derived_from"])
    chains = {}
    for cid in packet["queries"]:
        frontier, seen, sources = [(cid, [cid])], {cid}, {}
        while frontier:
            joined = []
            for node, chain in frontier:
                for parent in links.get(node, ()):
                    if parent in seen:
                        continue
                    seen.add(parent)
                    if parent in links:
                        joined.append((parent, chain + [parent]))
                    else:
                        sources[parent] = chain + [parent]
            frontier = joined
        chains[cid] = sources
    return chains


def solve(packet):
    results, meter = run_laws(packet, sorted(law["id"] for law in packet["laws"]), _search)
    return assemble(packet, results, _trace(packet), meter)
