"""Finite functions, observations and reversible disagreement counts."""

from bisect import bisect_left, bisect_right
from collections import defaultdict
from dataclasses import dataclass
from itertools import accumulate
from operator import or_

from genesis.contract.families import domain_points, enumerate_family, families_for, signature


@dataclass(frozen=True)
class Observation:
    id: str
    law: str
    inputs: tuple
    value: int
    tolerance: int

    @classmethod
    def read(cls, row):
        return cls(row["id"], row["law"], tuple(row["inputs"]), row["value"], row["tolerance"])

    def clashes(self, other):
        return abs(self.value - other.value) > self.tolerance + other.tolerance


class Index:
    """One bit per distinct function, built without observation values."""

    def __init__(self, arity, allowed):
        points = domain_points(arity)
        bins = {point: defaultdict(int) for point in points}
        seen = set()
        self.rules = []
        self.predictions = 0
        for family in families_for(arity, allowed):
            for params in enumerate_family(family):
                outputs = signature(family, params)
                self.predictions += len(points)
                if outputs in seen:
                    continue
                seen.add(outputs)
                bit = 1 << len(self.rules)
                self.rules.append((family, params))
                for point, value in zip(points, outputs):
                    bins[point][value] |= bit

        self.all = (1 << len(self.rules)) - 1
        self.columns = {}
        for point, groups in bins.items():
            values = sorted(groups)
            masks = accumulate((groups[v] for v in values), or_, initial=0)
            self.columns[point] = values, list(masks)

    def match(self, row):
        values, masks = self.columns[row.inputs]
        lo = bisect_left(values, row.value - row.tolerance)
        hi = bisect_right(values, row.value + row.tolerance)
        return masks[hi] ^ masks[lo]

    def witness(self, mask):
        if not mask:
            raise ValueError("no witness for an empty set")
        family, params = self.rules[(mask & -mask).bit_length() - 1]
        return {"family": family, "params": list(params)}


class Counts:
    """Partition functions by exact miss count, including excluded functions.

    Each retained column is also an inverted dependency list. Both directions
    move only bits in the disagreement mask. Saturating at K would break undo.
    """

    def __init__(self, index):
        self.index = index
        self.buckets = [index.all]
        self.cells = {}  # record ID -> (immutable observation version, agreement mask)

    def add(self, row, match):
        if row.id in self.cells:
            raise ValueError("remove the old version before adding evidence")
        self.cells[row.id] = row, match
        b = self.buckets
        b.append(0)
        for j in range(len(b) - 1, 0, -1):
            b[j] = (b[j] & match) | (b[j - 1] & ~match)
        b[0] &= match

    def drop(self, rid):
        _, match = self.cells.pop(rid)
        b = self.buckets
        for j in range(len(b) - 1):
            b[j] = (b[j] & match) | (b[j + 1] & ~match)
        b.pop()

    def reconcile(self, live):
        for rid, (old, _) in list(self.cells.items()):
            if live.get(rid) != old:
                self.drop(rid)

    def at_most(self, k):
        # Buckets are disjoint.
        return sum(self.buckets[:max(0, k + 1)])

    def misses(self, ordinal):
        if not 0 <= ordinal < len(self.index.rules):
            raise IndexError(ordinal)
        bit = 1 << ordinal
        return tuple(row for row, match in self.cells.values() if not match & bit)
