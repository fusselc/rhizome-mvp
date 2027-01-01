"""Machinery every system shares: the work meter, last-parameter solving, answer assembly."""

from ..contract.answer import ANSWER_SCHEMA
from ..contract.families import FAMILIES, enumerate_family, families_for, predict, signature
from ..contract.packet import MAX_FAULTS


class OutOfWork(Exception):
    pass


class Meter:
    """Counts one kind of work. Each system runs its own meters, so counts are self-reported."""

    def __init__(self, limit):
        self.limit = limit
        self.used = 0

    @property
    def left(self):
        return self.limit - self.used

    def charge(self, units=1):
        if self.used + units > self.limit:
            raise OutOfWork
        self.used += units


class Work:
    """Separate allowances, because the two kinds of unit do not cost the same.

    inference: checking one record against one rule, partial rule or box of rules.
    traversal: following one derived_from link, carrying one known source across a link,
    or weighing one pair of records. Building an index of the packet and writing out a
    finished chain are free for every system.
    """

    def __init__(self, limits):
        self.inference = Meter(limits["inference"])
        self.traversal = Meter(limits["traversal"])


class LawResult:
    """Admissible rules found so far. complete means the search ruled out all others."""

    def __init__(self):
        self.found = {}  # (family, params) -> frozenset of disagreeing record ids
        self.complete = False


def records_by_law(packet):
    out = {law["id"]: [] for law in packet["laws"]}
    for r in sorted(packet["records"], key=lambda r: r["id"]):
        out[r["law"]].append(r)
    return out


def agrees(rule, record):
    family, params = rule
    return abs(record["value"] - predict(family, params, record["inputs"])) <= record["tolerance"]


def prefixes(family):
    """Every setting of all parameters except the last."""
    return sorted({params[:-1] for params in enumerate_family(family)})


def solve_last(family, prefix, record):
    """Values of the last parameter for which the rule agrees with one record."""
    lo, hi = record["value"] - record["tolerance"], record["value"] + record["tolerance"]
    _, p_lo, p_hi = FAMILIES[family][1][-1]
    x = record["inputs"][0]
    everything = range(p_lo, p_hi + 1)
    if family == "modular":
        m, a = prefix
        return [(r - a * x) % m for r in range(max(lo, 0), min(hi, m - 1) + 1)]
    if family == "threshold":
        t, low = prefix
        if x < t:
            return everything if lo <= low <= hi else ()
        base = 0
    elif family == "gated":
        t, a = prefix
        if record["inputs"][1] >= t:
            return everything if lo <= a * x <= hi else ()
        return [b for b in everything if lo <= b * x <= hi]
    else:
        base = predict(family, prefix + (0,), record["inputs"])
    return range(max(lo - base, p_lo), min(hi - base, p_hi) + 1)


def _rule_json(rule):
    return {"family": rule[0], "params": list(rule[1])}


def assemble(packet, results, chains, work):
    """Turn search results into an answer. Only claims what the finished work supports.

    chains holds only the queries whose sources were fully traced.
    """
    laws, labels, certain = {}, {}, {}
    by_law = records_by_law(packet)
    for law_id, result in results.items():
        rules = sorted(result.found)
        other = None
        if rules:
            first = signature(*rules[0])
            other = next((r for r in rules if signature(*r) != first), None)
        if other:
            laws[law_id] = {"status": "underdetermined", "witnesses": [_rule_json(rules[0]), _rule_json(other)]}
        elif result.complete and rules:
            laws[law_id] = {"status": "determined", "rule": _rule_json(rules[0])}
        else:
            laws[law_id] = {"status": "unresolved"}
        done = certain[law_id] = result.complete and bool(rules)
        for r in by_law[law_id]:
            hits = [r["id"] in v for v in result.found.values()]
            if any(hits) and not all(hits):
                labels[r["id"]] = "undetermined"
            elif not done:
                labels[r["id"]] = "unresolved"
            else:
                labels[r["id"]] = "contradictory" if hits[0] else "consistent"

    law_of = {r["id"]: r["law"] for r in packet["records"]}
    claims = {cid: {"status": "unresolved", "sources": {}} for cid in packet["queries"]}
    for cid, sources in chains.items():
        touched = {law_of[r] for r in sources}
        hits = [
            [not v.isdisjoint(sources) for v in results[law].found.values()] for law in touched if certain[law]
        ]
        if any(all(h) for h in hits):
            status = "tainted"
        elif len(hits) < len(touched):
            status = "unresolved"
        else:
            status = "indeterminate" if any(any(h) for h in hits) else "sound"
        claims[cid] = {"status": status, "sources": sources}
    return {
        "schema": ANSWER_SCHEMA,
        "laws": laws,
        "records": labels,
        "claims": claims,
        "work": {"inference": work.inference.used, "traversal": work.traversal.used},
    }


def run_laws(packet, order, search, meter):
    """Search laws in the given order until done or out of work."""
    by_law = records_by_law(packet)
    allowed = packet["task"]["families"]
    families = {law["id"]: families_for(law["arity"], allowed) for law in packet["laws"]}
    results = {law_id: LawResult() for law_id in sorted(families)}
    try:
        for law_id in order:
            search(families[law_id], by_law[law_id], results[law_id], meter)
            results[law_id].complete = True
    except OutOfWork:
        pass
    return results


def trace_queries(packet, trace, meter):
    """Trace queries in id order. A query cut short by the allowance is left out."""
    chains = {}
    try:
        for cid in sorted(packet["queries"]):
            chains[cid] = trace(cid, meter)
    except OutOfWork:
        pass
    return chains


__all__ = [
    "LawResult",
    "MAX_FAULTS",
    "Meter",
    "OutOfWork",
    "Work",
    "agrees",
    "assemble",
    "prefixes",
    "records_by_law",
    "run_laws",
    "solve_last",
    "trace_queries",
]
