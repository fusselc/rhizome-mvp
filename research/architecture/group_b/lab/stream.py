"""Study B: four ways to keep a law's conclusions up to date while evidence comes and goes.

All four share one kernel, so they differ only in what they remember. The kernel groups
rules by every parameter except the last (a prefix) and lets each record vote for the
values of the last parameter it allows. One cell, a record checked against a prefix, costs
one unit. A prefix is excluded once no value can have at most MAX_FAULTS misses.
"""

from contextlib import closing
from functools import cache, lru_cache

from genesis.contract.families import FAMILIES, families_for, signature
from genesis.contract.packet import MAX_FAULTS
from genesis.investigators.common import prefixes, solve_last

signature = lru_cache(maxsize=None)(signature)


@cache
def _shapes(arity):
    """(family, prefix, lowest last parameter, number of last parameters) in published order."""
    out = []
    for family in families_for(arity):
        _, low, high = FAMILIES[family][1][-1]
        for prefix in prefixes(family):
            out.append((family, prefix, low, prefix[0] if family == "modular" else high - low + 1))
    return out


class Column:
    """One prefix with the cells checked so far."""

    __slots__ = ("cells", "excluded", "family", "low", "prefix", "votes")

    def __init__(self, family, prefix, low, size):
        self.family, self.prefix, self.low = family, prefix, low
        self.votes = [0] * size
        self.cells = {}  # record id -> values of the last parameter it allows
        self.excluded = False

    def put(self, rid, values):
        self.cells[rid] = values
        for v in values:
            self.votes[v - self.low] += 1
        self.excluded = max(self.votes) < len(self.cells) - MAX_FAULTS

    def drop(self, rid):
        values = self.cells.pop(rid)
        for v in values:
            self.votes[v - self.low] -= 1
        self.excluded = max(self.votes) < len(self.cells) - MAX_FAULTS
        return values

    def rules(self):
        needed = len(self.cells) - MAX_FAULTS
        for i, count in enumerate(self.votes):
            if count >= needed:
                yield self.low + i


def _conclusion(columns):
    """The meaning all admissible rules share, or None if they differ."""
    only = None
    for c in columns:
        for last in c.rules():
            meaning = signature(c.family, c.prefix + (last,))
            if only is None:
                only = meaning
            elif meaning != only:
                return None
    return only


class Recompute:
    """Remembers nothing: every event starts the search again."""

    def __init__(self, arity):
        self.arity = arity
        self.live = {}
        self.units = 0  # cells checked
        self.cells = 0  # cells kept for the next event
        self.columns = self._blank()

    def _blank(self):
        return [Column(*shape) for shape in _shapes(self.arity)]

    def _check(self, column, r):
        self.units += 1
        column.put(r["id"], solve_last(column.family, column.prefix, r))

    def _resume(self, column, without=None):
        """Check further live records, in arrival order, until excluded or none are left."""
        for rid, r in self.live.items():
            if column.excluded:
                return
            if rid not in column.cells and rid != without:
                self._check(column, r)

    def _search(self, without=None):
        for c in self._blank():
            self._resume(c, without)
            if not c.excluded:
                yield c

    def _surviving(self):
        return self.columns

    def _surviving_without(self, rid):
        return self._search(rid)

    def _added(self, r):
        self.columns = list(self._search())

    def _retracted(self, rid):
        self.columns = list(self._search())

    def apply(self, kind, r):
        if kind == "add":
            self.live[r["id"]] = r
            self._added(r)
        else:
            del self.live[r["id"]]
            self._retracted(r["id"])

    def report(self):
        """The law's status, every admissible rule with its misses, and each record's label."""
        rules = {}
        for c in self._surviving():
            for last in c.rules():
                rules[(c.family, c.prefix + (last,))] = frozenset(rid for rid, values in c.cells.items() if last not in values)
        sets = set(rules.values())
        some = frozenset().union(*sets)
        every = frozenset.intersection(*sets)
        return {
            "status": "underdetermined" if _conclusion(self._surviving()) is None else "determined",
            "rules": rules,
            "labels": {rid: "contradictory" if rid in every else "undetermined" if rid in some else "consistent" for rid in self.live},
        }

    def audit(self):
        """record id -> would the conclusion change if that record were withdrawn?"""
        now, changed = _conclusion(self._surviving()), {}
        for rid in list(self.live):
            # Two differing rules settle the question, so every system may stop early there.
            with closing(self._surviving_without(rid)) as columns:
                changed[rid] = _conclusion(columns) != now
        return changed


class Live(Recompute):
    """Remembers the prefixes still possible, but not why the others were excluded."""

    def _added(self, r):
        for c in self.columns:
            self._check(c, r)
        self.columns = [c for c in self.columns if not c.excluded]
        self.cells = sum(len(c.cells) for c in self.columns)

    def _retracted(self, rid):
        self.columns = list(self._search())
        self.cells = sum(len(c.cells) for c in self.columns)


class Ledger(Recompute):
    """Remembers every cell it has checked, including those that justify an exclusion."""

    def _surviving(self):
        return [c for c in self.columns if not c.excluded]

    def _check(self, column, r):
        super()._check(column, r)
        self.cells += 1

    def _added(self, r):
        for c in self.columns:
            if not c.excluded:
                self._check(c, r)

    def _retracted(self, rid):
        for c in self.columns:
            if rid in c.cells:
                c.drop(rid)
                self.cells -= 1
                self._resume(c)

    def _surviving_without(self, rid):
        """Withdraw a record, look, and put it back. Cells checked meanwhile are kept."""
        for c in self.columns:
            if rid not in c.cells:
                continue  # excluded by other records, so still excluded
            values = c.drop(rid)
            try:
                self._resume(c, rid)
                if not c.excluded:
                    yield c
            finally:
                c.put(rid, values)


class View(Ledger):
    """Incremental view maintenance: checks every cell on arrival, needed or not."""

    def _added(self, r):
        for c in self.columns:
            self._check(c, r)


SYSTEMS = {"recompute": Recompute, "live": Live, "view": View, "ledger": Ledger}
