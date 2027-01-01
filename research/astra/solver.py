"""Astra development investigators. Only the Genesis public contract is imported."""

import sys
from bisect import bisect_left, bisect_right
from collections import Counter, deque
from itertools import combinations
from random import Random

from genesis.contract.answer import ANSWER_SCHEMA
from genesis.contract.codec import dumps, loads
from genesis.contract.families import domain_points, enumerate_family, families_for, signature
from genesis.contract.packet import MAX_FAULTS, validate_packet

POLICIES = ("cheap", "popular", "adaptive", "shuffled", "wait", "plan", "prefix", "frontier", "masked")
UNKNOWN = "unresolved"


class Index:
    """One bit per distinct function. Built from public formulas, never observations."""

    def __init__(self, arity, families):
        functions = {}
        for family in families_for(arity, families):
            for params in enumerate_family(family):
                functions.setdefault(signature(family, params), (family, params))
        self.rules = list(functions.values())
        self.all = (1 << len(functions)) - 1
        self.columns = {}
        for point, outputs in zip(domain_points(arity), zip(*functions), strict=True):
            bins = {}
            for i, value in enumerate(outputs):
                bins[value] = bins.get(value, 0) | (1 << i)
            values = sorted(bins)
            prefix = [0]
            for value in values:
                prefix.append(prefix[-1] | bins[value])
            self.columns[point] = values, prefix

    def match(self, row):
        values, prefix = self.columns[tuple(row["inputs"])]
        y, t = row["value"], row["tolerance"]
        return prefix[bisect_right(values, y + t)] ^ prefix[bisect_left(values, y - t)]

    def witness(self, mask):
        family, params = self.rules[(mask & -mask).bit_length() - 1]
        return {"family": family, "params": list(params)}


class Bounds:
    """After j checks, levels[k] contains the rules with at most k misses."""

    def __init__(self, index, ids):
        self.index = index
        self.unread = set(ids)
        self.levels = [index.all] * (MAX_FAULTS + 1)
        self.hits = {}

    def read(self, row):
        rid = row["id"]
        self.unread.remove(rid)
        match = self.hits[rid] = self.index.match(row)
        for k in range(MAX_FAULTS, 0, -1):
            self.levels[k] = (self.levels[k] & match) | self.levels[k - 1]
        self.levels[0] &= match
        if not self.outer:
            raise ValueError("packet violates the existence promise")

    @property
    def outer(self):
        return self.levels[-1]

    @property
    def inner(self):
        slack = MAX_FAULTS - len(self.unread)
        return self.levels[slack] if slack >= 0 else 0

    def law(self):
        if self.outer.bit_count() == 1:
            return {"status": "determined", "rule": self.index.witness(self.outer)}
        if self.inner.bit_count() >= 2:
            second = self.inner & (self.inner - 1)
            return {"status": "underdetermined",
                    "witnesses": [self.index.witness(m) for m in (self.inner, second)]}
        return {"status": UNKNOWN}

    def local(self, sources):
        """Joint agreement for one law. Unknown sources can only shrink 'good'."""
        good = self.outer
        for rid in sources:
            if rid in self.hits:
                good &= self.hits[rid]
        if not good:
            return "tainted"
        if not self.unread.isdisjoint(sources):
            return UNKNOWN
        if good == self.outer:
            return "sound"
        if self.inner & good and self.inner & ~good:
            return "indeterminate"
        return UNKNOWN


def trace(packet, work):
    """One backward BFS per query. Discard a cut-off trace, retain its charges."""
    parents = {c["id"]: c["derived_from"] for c in packet["claims"]}
    complete = {}
    for query in sorted(packet["queries"]):
        paths = {query: [query]}
        queue = deque([query])
        sources = {}
        while queue:
            node = queue.popleft()
            if node not in parents:
                sources[node] = paths[node]
                continue
            for ref in parents[node]:
                if work["traversal"] == packet["limits"]["traversal"]:
                    return complete
                work["traversal"] += 1
                if ref not in paths:
                    paths[ref] = paths[node] + [ref]
                    queue.append(ref)
        complete[query] = sources
    return complete


def plan(cost, groups, budget):
    """Exact static coverage control. Genesis has eight laws."""
    if sum(cost.values()) <= budget:
        return set(cost)
    best_key, selected = None, ()
    for size in range(len(cost) + 1):
        for subset in combinations(sorted(cost), size):
            price = sum(cost[l] for l in subset)
            if price > budget:
                continue
            covered = sum(set(g).issubset(subset) for g in groups.values())
            incidence = sum(len(set(g).intersection(subset)) for g in groups.values())
            key = (-covered, -incidence, price, subset)
            if best_key is None or key < best_key:
                best_key, selected = key, subset
    return set(selected)


def scrambled(groups, laws):
    # One fixed, nontrivial cycle. True evidence and verdicts never move.
    order = sorted(laws)
    Random(0).shuffle(order)
    mapping = dict(zip(order, order[1:] + order[:1]))
    return {q: {mapping[l] for l in group} for q, group in groups.items()}


def verdict(labels, wait=False):
    if wait and UNKNOWN in labels:
        return UNKNOWN
    if "tainted" in labels:
        return "tainted"
    if UNKNOWN in labels:
        return UNKNOWN
    return "indeterminate" if "indeterminate" in labels else "sound"


def solve(packet, policy):
    if policy not in POLICIES:
        raise ValueError(policy)
    work = {"inference": 0, "traversal": 0}
    chains = trace(packet, work)
    rows = {r["id"]: r for r in packet["records"]}
    groups = {}
    for q, paths in chains.items():
        group = groups[q] = {}
        for rid in paths:
            group.setdefault(rows[rid]["law"], set()).add(rid)

    indexes, states = {}, {}
    for law in packet["laws"]:
        lid, arity = law["id"], law["arity"]
        if arity not in indexes:
            indexes[arity] = Index(arity, packet["task"]["families"])
        states[lid] = Bounds(indexes[arity], (r for r in rows if rows[r]["law"] == lid))

    budget = packet["limits"]["inference"]
    cost = {lid: len(s.unread) for lid, s in states.items()}
    planned = plan(cost, groups, budget) if policy in ("plan", "prefix") else set()
    priority = scrambled(groups, states) if policy == "shuffled" else groups
    popularity = Counter(lid for group in groups.values() for lid in group)
    frequency = Counter(rid for paths in chains.values() for rid in paths)
    partial = policy in ("prefix", "frontier", "masked")
    dynamic = policy in ("frontier", "masked")
    # Local conclusions are updated only where a new observation can matter.
    labels = {q: dict.fromkeys(group, UNKNOWN) for q, group in groups.items()}

    while work["inference"] < budget:
        left = budget - work["inference"]
        prices = {l: len(s.unread) for l, s in states.items() if s.unread}
        choices = [l for l in prices if partial or prices[l] <= left]
        if policy == "plan":
            choices = [l for l in choices if l in planned]
        if not choices:
            break

        weight = Counter()
        demand = Counter()
        if policy == "popular":
            weight = popularity
        elif policy in ("plan", "prefix"):
            weight = Counter({l: prices[l] for l in choices if l in planned})
            demand = frequency
        elif policy != "cheap":
            for q, local in labels.items():
                if verdict(local.values(), policy == "wait") != UNKNOWN:
                    continue
                if policy == "shuffled":
                    pending = sorted(priority[q].intersection(prices))
                else:
                    pending = [l for l, status in local.items() if status == UNKNOWN]
                for lid in pending:
                    weight[lid] += 1 / len(pending)
                    if dynamic:
                        demand.update(groups[q][lid])

        lid = min(choices, key=lambda l: (-weight[l] / prices[l], prices[l], l))
        state = states[lid]
        order = sorted(state.unread, key=lambda rid: (-demand[rid], rid))
        for rid in order[:1 if dynamic else left]:
            work["inference"] += 1
            state.read(rows[rid])
        for q, group in groups.items():
            if lid in group:
                labels[q][lid] = state.local(group[lid])

    # Mask only at output, so the ablation pays for exactly the same checks.
    visible = {l for l, s in states.items() if policy != "masked" or not s.unread}
    records = dict.fromkeys(rows, UNKNOWN)
    tags = {"sound": "consistent", "tainted": "contradictory",
            "indeterminate": "undetermined", UNKNOWN: UNKNOWN}
    for lid in visible:
        state = states[lid]
        for rid in state.hits:
            records[rid] = tags[state.local([rid])]
    claims = {}
    for q in packet["queries"]:
        status = UNKNOWN
        if q in labels:
            local = [v if l in visible else UNKNOWN for l, v in labels[q].items()]
            status = verdict(local, policy == "wait")
        claims[q] = {"status": status, "sources": chains.get(q, {})}
    return {
        "schema": ANSWER_SCHEMA, "work": work, "records": records, "claims": claims,
        "laws": {l: s.law() if l in visible else {"status": UNKNOWN} for l, s in states.items()},
    }


if __name__ == "__main__":
    packet = validate_packet(loads(sys.stdin.buffer.read()))
    sys.stdout.buffer.write(dumps(solve(packet, sys.argv[1])))
