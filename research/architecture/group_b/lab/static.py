"""Study A: three search cores, three law orders and three uses of conflict, freely combined.

Every cell answers the Genesis task from the public packet alone, through the harness's own
meters, tracers and answer assembly. The cells table/id/flat and graph/id/flat are the
published `table` and `graph` systems, unit for unit.
"""

from collections import Counter
from functools import lru_cache
from itertools import product

from genesis.contract.families import families_for
from genesis.contract.packet import MAX_FAULTS
from genesis.investigators.common import Work, agrees, assemble, prefixes, records_by_law, run_laws, solve_last, trace_queries
from genesis.investigators.graph_core import _tracer as graph_tracer
from genesis.investigators.graph_core import replicate_edges
from genesis.investigators.table import _tracer as table_tracer

CORES = ("table", "early", "graph")
ORDERS = ("id", "clash", "cheap")
BOUNDS = ("flat", "reorder", "constraint")
CELLS = tuple(product(CORES, ORDERS, BOUNDS))
# Not preregistered, added before the freeze: rows ordered for selectivity, ignoring conflict.
SPREAD_CELLS = tuple((core, "id", f"{bound}+spread") for core in CORES for bound in BOUNDS)

prefixes = lru_cache(maxsize=None)(prefixes)


def contested(records):
    """(ids at contested sites, how many of them must be false), for the records of one law.

    A site is one input. No value satisfies more than `most` of its records, so at least
    size - most of them are false whatever the law is.
    """
    sites = {}
    for r in records:
        sites.setdefault(tuple(r["inputs"]), []).append(r)
    inside, loss = set(), 0
    for site in sites.values():
        # Some largest agreeing group always agrees on the lower end of a member's interval.
        most = max(sum(abs(r["value"] - low) <= r["tolerance"] for r in site) for low in (r["value"] - r["tolerance"] for r in site))
        if most < len(site):
            inside |= {r["id"] for r in site}
            loss += len(site) - most
    return inside, loss


def clashes(packet):
    """law id -> number of replicate pairs that cannot both be right."""
    count = {law["id"]: 0 for law in packet["laws"]}
    for a, b in replicate_edges(packet):
        count[a["law"]] += abs(a["value"] - b["value"]) > a["tolerance"] + b["tolerance"]
    return count


def law_order(packet, order):
    ids = sorted(law["id"] for law in packet["laws"])
    if order == "id":
        return ids
    if order == "clash":
        count = clashes(packet)
        return sorted(ids, key=lambda i: (-count[i], i))
    by_law = records_by_law(packet)
    allowed = packet["task"]["families"]
    size = {law["id"]: sum(len(prefixes(f)) for f in families_for(law["arity"], allowed)) for law in packet["laws"]}
    return sorted(ids, key=lambda i: (size[i] * len(by_law[i]), i))


def spread(records):
    """Distinct inputs first, then second records at the same inputs, and so on."""
    seen, turn = Counter(), {}
    for r in records:
        site = tuple(r["inputs"])
        turn[r["id"]] = seen[site]
        seen[site] += 1
    return sorted(records, key=lambda r: turn[r["id"]])  # stable, so ids break ties


def _plan(records, bound):
    """(records in the order to check them, how many come first, misses allowed among those)."""
    bound, _, order = bound.partition("+")
    if order:
        records = spread(records)
    if bound == "flat":
        return records, len(records), MAX_FAULTS
    inside, loss = contested(records)
    outside = [r for r in records if r["id"] not in inside]
    rows = outside + [r for r in records if r["id"] in inside]
    return rows, len(outside), MAX_FAULTS - loss if bound == "constraint" else MAX_FAULTS


def _table_search(bound, early):
    def search(families, records, result, meter):
        rows, first, spare = _plan(records, bound)
        needed = len(rows) - MAX_FAULTS
        for family in families:
            for prefix in prefixes(family):
                votes, columns, empty, best = Counter(), [], 0, 0
                for seen, row in enumerate(rows, 1):
                    meter.charge()
                    values = solve_last(family, prefix, row)
                    columns.append((row["id"], values))
                    votes.update(values)
                    if early:
                        best = max(best, max((votes[v] for v in values), default=0))
                        lost = seen - best  # misses of the best value of the last parameter so far
                    else:
                        empty += not values
                        lost = empty  # misses of every value
                    if lost > (spare if seen <= first else MAX_FAULTS):
                        break
                else:
                    for last, count in votes.items():
                        if count >= needed:
                            misses = frozenset(rid for rid, values in columns if last not in values)
                            result.found[(family, prefix + (last,))] = misses

    return search


def _graph_search(bound):
    """The published anchor search. A tighter bound needs fewer anchors to be exhaustive."""

    def search(families, records, result, meter):
        rows, first, spare = _plan(records, bound)
        anchors = rows[: spare + 1]
        if len(anchors) > first:  # too few uncontested records to anchor on them alone
            anchors = rows[: MAX_FAULTS + 1]
        early_rows = {r["id"] for r in rows[:first]}
        for skipped, anchor in enumerate(anchors):
            walk = rows[skipped + 1 :]
            for family in families:
                for prefix in prefixes(family):
                    meter.charge()
                    for last in solve_last(family, prefix, anchor):
                        rule = (family, prefix + (last,))
                        repeat = False
                        for earlier in anchors[:skipped]:
                            meter.charge()
                            if agrees(rule, earlier):
                                repeat = True  # already decided from that anchor
                                break
                        if repeat:
                            continue
                        misses = [a["id"] for a in anchors[:skipped]]
                        for r in walk:
                            meter.charge()
                            if not agrees(rule, r):
                                misses.append(r["id"])
                                if len(misses) > (spare if r["id"] in early_rows else MAX_FAULTS):
                                    break
                        else:
                            result.found[rule] = frozenset(misses)

    return search


def solve(packet, core, order, bound):
    work = Work(packet["limits"])
    if order == "clash" or not bound.startswith("flat"):
        work.traversal.charge(len(replicate_edges(packet)))  # as the harness charges for edges
    search = _graph_search(bound) if core == "graph" else _table_search(bound, core == "early")
    results = run_laws(packet, law_order(packet, order), search, work.inference)
    tracer = graph_tracer(packet, {}) if core == "graph" else table_tracer(packet)
    return assemble(packet, results, trace_queries(packet, tracer, work.traversal), work)
