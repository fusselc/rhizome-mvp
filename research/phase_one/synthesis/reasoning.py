"""Bounded proofs and source tracing. No evaluator or generator imports."""

from collections import defaultdict, deque
from itertools import combinations

UNKNOWN = "unresolved"
RECORD = {"tainted": "contradictory", "sound": "consistent",
          "indeterminate": "undetermined", UNKNOWN: UNKNOWN}


class Work:
    """Local diagnostics only. A group lookup is one inference check."""

    def __init__(self, limits):
        self.left = dict(limits)
        self.used = dict.fromkeys(("inference", "traversal"), 0)

    def charge(self, kind):
        if self.left[kind] <= 0:
            raise ValueError("exhausted " + kind)
        self.left[kind] -= 1
        self.used[kind] += 1


def trace(packet, live, work):
    """Follow links from the query downward. Never expose a partial trace."""
    parents = {c["id"]: c["derived_from"] for c in packet["claims"]}
    paths = {}
    for q in sorted(packet["queries"]):
        seen = {q: [q]}
        pending = deque([q])
        sources = {}
        while pending:
            node = pending.popleft()
            if node not in parents:
                sources[node] = seen[node]
                continue
            for parent in parents[node]:
                if not work.left["traversal"]:
                    return paths
                work.charge("traversal")
                if parent not in seen:
                    seen[parent] = seen[node] + [parent]
                    pending.append(parent)
        # The revision experiment can suspend a leaf without changing the DAG.
        if sources.keys() <= live.keys():
            paths[q] = sources
    return paths


def conflicts(rows, work):
    """Pay for every comparison, even when a pair turns out compatible.

    A matching of disjoint conflicts is a conservative loss bound. It avoids
    double counting a single outlier that clashes with many replicates.
    """
    by_site = defaultdict(list)
    for rid in sorted(rows):
        by_site[rows[rid].inputs].append(rid)
    for ids in by_site.values():
        for a, b in combinations(ids, 2):
            if not work.left["traversal"]:
                return
            work.charge("traversal")
            if rows[a].clashes(rows[b]):
                yield a, b


def disjoint(pairs, unread):
    taken = set()
    for a, b in pairs:
        if a in unread and b in unread and a not in taken and b not in taken:
            taken.update((a, b))
            yield a, b


def combine(labels):
    if "tainted" in labels:
        return "tainted"
    if UNKNOWN in labels or not labels:
        return UNKNOWN
    return "indeterminate" if "indeterminate" in labels else "sound"


class Law:
    """Snapshot-local deductions. Exclusions from clashes expire on every read."""

    def __init__(self, rows, counts, pairs, k, trusted, partial):
        self.rows, self.counts, self.pairs = rows, counts, pairs
        self.k, self.trusted, self.partial = k, trusted, partial
        self.unread = rows.keys() - counts.cells.keys()
        self.refresh()

    def refresh(self):
        self.reserved = tuple(disjoint(self.pairs, self.unread))
        if self.k is None:
            self.outer, self.inner = self.counts.index.all, 0
        else:
            self.outer = self.counts.at_most(self.k - len(self.reserved))
            self.inner = self.counts.at_most(self.k - len(self.unread))
        # Only the validated public contract supplies an existence promise.
        self.feasible = bool(self.k is not None and self.outer and (self.trusted or self.inner))
        self.visible = self.feasible and (self.partial or not self.unread)

    def check(self, rid, work):
        work.charge("inference")
        row = self.rows[rid]
        self.counts.add(row, self.counts.index.match(row))
        self.unread.remove(rid)
        self.refresh()

    def verdict(self):
        if self.visible:
            witness = self.counts.index.witness
            if self.outer.bit_count() == 1:
                return {"status": "determined", "rule": witness(self.outer)}
            if self.inner.bit_count() >= 2:
                rest = self.inner & (self.inner - 1)
                return {"status": "underdetermined", "witnesses": [witness(self.inner), witness(rest)]}
        return {"status": UNKNOWN}

    def local(self, ids):
        if not self.feasible:
            return UNKNOWN
        if any(a in ids and b in ids for a, b in self.pairs):
            return "tainted"
        if not self.visible:
            return UNKNOWN
        good = self.outer
        for rid in ids:
            if rid in self.counts.cells:
                good &= self.counts.cells[rid][1]
        if not good:
            return "tainted"
        if not self.unread.isdisjoint(ids):
            return UNKNOWN
        if good == self.outer:
            return "sound"
        if good & self.inner and self.inner & ~good:
            return "indeterminate"
        return UNKNOWN

    def exclusion(self, ordinal):
        """Explain exclusion of an extensional rule with versioned evidence."""
        misses = self.counts.misses(ordinal)
        return {
            "rule": self.counts.index.witness(1 << ordinal),
            "k": self.k, "checked_misses": misses,
            "unavoidable": [(self.rows[a], self.rows[b]) for a, b in self.reserved],
            "excluded": self.k is not None and len(misses) + len(self.reserved) > self.k,
        }
