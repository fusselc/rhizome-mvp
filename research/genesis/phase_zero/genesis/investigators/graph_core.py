"""Graph search shared by the ordinary graph and Rhizome.

The two systems differ only in the edge weight they pass in. With every weight equal
the order falls back to ids, which is the ordinary unweighted graph. This isolates
Rhizome's mechanism: any difference in results or work comes from the weights alone.
"""

import heapq

from ..contract.families import families_for
from .common import MAX_FAULTS, agrees, assemble, prefixes, records_by_law, run_laws, solve_last


def replicate_neighbours(records):
    """Edges between records that report the same law at the same inputs."""
    groups = {}
    for r in records:
        groups.setdefault((r["law"], tuple(r["inputs"])), []).append(r)
    return {r["id"]: [o for o in group if o is not r] for group in groups.values() for r in group}


def _search_with(tension):
    def search(arity, records, result, meter):
        """Expand rules outward from anchor records.

        An admissible rule disagrees with at most MAX_FAULTS records, so it must agree
        with at least one of any MAX_FAULTS + 1 anchors. Trying that many is exhaustive.
        """
        calm_first = sorted(records, key=lambda r: (tension[r["id"]], r["id"]))
        anchors = calm_first[: MAX_FAULTS + 1]
        rest = sorted(calm_first[MAX_FAULTS + 1 :], key=lambda r: (-tension[r["id"]], r["id"]))
        for skipped, anchor in enumerate(anchors):
            walk = anchors[skipped + 1 :] + rest
            for family in families_for(arity):
                for prefix in prefixes(family):
                    meter.charge()
                    for last in solve_last(family, prefix, anchor):
                        rule = (family, prefix + (last,))
                        misses = [a["id"] for a in anchors[:skipped]]
                        repeat = False
                        for earlier in anchors[:skipped]:
                            meter.charge()
                            if agrees(rule, earlier):
                                repeat = True  # already decided from that anchor
                                break
                        if repeat:
                            continue
                        for r in walk:
                            meter.charge()
                            if not agrees(rule, r):
                                misses.append(r["id"])
                                if len(misses) > MAX_FAULTS:
                                    break
                        else:
                            result.found[rule] = frozenset(misses)

    return search


def _trace(packet, step_cost):
    """Cheapest derived_from path from each queried claim to every source record."""
    parents = {c["id"]: c["derived_from"] for c in packet["claims"]}
    chains = {}
    for cid in packet["queries"]:
        queue, done, sources = [(0, [cid])], set(), {}
        while queue:
            cost, chain = heapq.heappop(queue)
            node = chain[-1]
            if node in done:
                continue
            done.add(node)
            if node not in parents:
                sources[node] = chain
                continue
            for ref in parents[node]:
                if ref not in done:
                    heapq.heappush(queue, (cost + step_cost(ref), chain + [ref]))
        chains[cid] = sources
    return chains


def solve_graph(packet, tension, step_cost):
    """tension: record id -> weight. step_cost: node id -> cost of stepping onto it."""
    by_law = records_by_law(packet)
    order = sorted(by_law, key=lambda law_id: (-sum(tension[r["id"]] for r in by_law[law_id]), law_id))
    results, meter = run_laws(packet, order, _search_with(tension))
    return assemble(packet, results, _trace(packet, step_cost), meter)
