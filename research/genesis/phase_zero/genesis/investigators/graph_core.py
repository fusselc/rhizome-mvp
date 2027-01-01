"""Graph search shared by the ordinary graph, the degree-aware graph and both Rhizome forms.

The four differ in one thing: the weights they give to replicate edges, which join records
that report the same law at the same inputs. From those weights the core derives, in the
same way for all of them:

  * a record's tension: the sum of its edge weights
  * a claim's tension: that of the most tense record it rests on
  * the order in which laws are searched, and which records anchor or test a rule
  * the cheapest path to each source, where stepping onto a node costs STEP + its tension

With no weights every tension is zero, order falls back to ids, and the cheapest path is
the shortest one. That is the ordinary unweighted graph.
"""

import heapq
from itertools import combinations

from .common import (
    MAX_FAULTS,
    OutOfWork,
    Work,
    agrees,
    assemble,
    prefixes,
    records_by_law,
    run_laws,
    solve_last,
    trace_queries,
)

STEP = 20  # EXTENDS in the prototype's EDGE_TENSION_DEFAULTS, in hundredths


def replicate_edges(packet):
    """Pairs of records that report the same law at the same inputs, in id order."""
    groups = {}
    for r in sorted(packet["records"], key=lambda r: r["id"]):
        groups.setdefault((r["law"], tuple(r["inputs"])), []).append(r)
    pairs = [pair for group in groups.values() for pair in combinations(group, 2)]
    return sorted(pairs, key=lambda pair: (pair[0]["id"], pair[1]["id"]))


def record_tension(packet, weigh, meter):
    """One unit per edge weighed. Edges beyond the allowance count for nothing."""
    tension = {r["id"]: 0 for r in packet["records"]}
    if weigh:
        edges = replicate_edges(packet)[: meter.left]
        meter.charge(len(edges))
        for (a, b), weight in zip(edges, weigh(edges)):
            tension[a["id"]] += weight
            tension[b["id"]] += weight
    return tension


def claim_tension(packet, tension, meter):
    """Tension of the most tense record under each claim. One unit per link followed.

    The maximum is used because evidence shared by several branches would be counted
    more than once in a sum. This is what tells equal-length paths apart.
    """
    parents = {c["id"]: c["derived_from"] for c in packet["claims"]}
    known = {}

    def visit(ref):
        if ref not in parents:
            return tension[ref]
        if ref not in known:
            worst = 0
            for parent in parents[ref]:
                meter.charge()
                worst = max(worst, visit(parent))
            known[ref] = worst
        return known[ref]

    try:
        for cid in sorted(parents):
            visit(cid)
    except OutOfWork:
        pass
    return known


def _search_with(tension):
    def search(families, records, result, meter):
        """Expand rules outward from anchor records.

        An admissible rule disagrees with at most MAX_FAULTS records, so it must agree
        with at least one of any MAX_FAULTS + 1 anchors. Trying that many is exhaustive.
        """
        calm_first = sorted(records, key=lambda r: (tension[r["id"]], r["id"]))
        anchors = calm_first[: MAX_FAULTS + 1]
        rest = sorted(calm_first[MAX_FAULTS + 1 :], key=lambda r: (-tension[r["id"]], r["id"]))
        for skipped, anchor in enumerate(anchors):
            walk = anchors[skipped + 1 :] + rest
            for family in families:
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


def _tracer(packet, tension):
    """Cheapest derived_from path from a claim to every source record (Dijkstra)."""
    parents = {c["id"]: c["derived_from"] for c in packet["claims"]}

    def trace(cid, meter):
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
                meter.charge()
                if ref not in done:
                    heapq.heappush(queue, (cost + STEP + tension.get(ref, 0), chain + [ref]))
        return sources

    return trace


def solve_graph(packet, weigh=None):
    """weigh: list of replicate edges -> list of weights, or None for no weights at all."""
    work = Work(packet["limits"])
    tension = record_tension(packet, weigh, work.traversal)
    by_law = records_by_law(packet)
    order = sorted(by_law, key=lambda law_id: (-sum(tension[r["id"]] for r in by_law[law_id]), law_id))
    results = run_laws(packet, order, _search_with(tension), work.inference)
    nodes = {**tension, **claim_tension(packet, tension, work.traversal)} if weigh else tension
    return assemble(packet, results, trace_queries(packet, _tracer(packet, nodes), work.traversal), work)
