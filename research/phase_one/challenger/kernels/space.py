"""The hypothesis space as bitmaps: one 32-bit lane per partial rule, one bit per last parameter.

A bitmap over all rules is one Python integer. missed(record) is the set of rules that
disagree with a record. It is built lane by lane from the published formulas, because for a
fixed partial rule the agreeing values of the last parameter are a window or a rotation.
Nothing is compiled ahead of time except the list of partial rules.
"""

import struct
from functools import lru_cache

from genesis.contract.families import FAMILIES, families_for, predict

LANE = 32


class _Windows(dict):
    """start -> lane with the bits start .. start + span, cut to the lane's size."""

    def __init__(self, span, size):
        self.span, self.full = span, (1 << size) - 1

    def __missing__(self, start):
        width = self.span + 1
        if start >= 0:
            lane = ((1 << width) - 1) << start if start < LANE else 0
        else:
            lane = (1 << width + start) - 1 if width + start > 0 else 0
        self[start] = lane = lane & self.full
        return lane


class Space:
    """Every rule of the given arity drawn from the allowed families."""

    def __init__(self, arity, families=FAMILIES):
        self.arity = arity
        self.families = families_for(arity, families)
        self.partial = []  # lane -> (family, all parameters but the last, lowest last value)
        sizes = []
        for family in self.families:
            *first, (_, low, high) = FAMILIES[family][1]
            for prefix in _products(first):
                if family == "modular":
                    if prefix[1] >= prefix[0]:
                        continue
                    sizes.append(min(high, prefix[0] - 1) - low + 1)
                else:
                    sizes.append(high - low + 1)
                self.partial.append((family, prefix, low))
        self.rules = sum(sizes)
        self.lanes = struct.Struct(f"<{len(sizes)}I")
        self.valid = self._join([(1 << size) - 1 for size in sizes])
        self._base = {}  # point -> additive families' values without their last parameter
        self._turns = {}  # point -> for each (m, a), the rotation a*x mod m
        self._windows = {}  # (span, size) -> _Windows

    def _join(self, lanes):
        return int.from_bytes(self.lanes.pack(*lanes), "little")

    def _window(self, span, size):
        key = span, size
        if key not in self._windows:
            self._windows[key] = _Windows(span, size)
        return self._windows[key]

    def matched(self, point, value, tolerance):
        """Bitmap of the rules within tolerance of value at point."""
        low, high = value - tolerance, value + tolerance
        lanes = []
        for family in self.families:
            lanes += getattr(self, "_" + family)(point, low, high)
        return self._join(lanes)

    def missed(self, record):
        return self.valid ^ self.matched(tuple(record["inputs"]), record["value"], record["tolerance"])

    def _additive(self, family, point, low, high):
        """family(prefix, last) = g(prefix) + last, so the agreeing values are one window."""
        *first, (_, bottom, top) = FAMILIES[family][1]
        key = family, point
        base = self._base.get(key)
        if base is None:
            base = self._base[key] = [predict(family, (*p, bottom), point) for p in _products(first)]
        window = self._window(high - low, top - bottom + 1)
        return [window[low - g] for g in base]

    def _affine(self, point, low, high):
        return self._additive("affine", point, low, high)

    def _quadratic(self, point, low, high):
        return self._additive("quadratic", point, low, high)

    def _affine2(self, point, low, high):
        return self._additive("affine2", point, low, high)

    def _modular(self, point, low, high):
        """(a*x + b) mod m: the agreeing b are the agreeing residues rotated by a*x."""
        turns = self._turns.get(point)
        if turns is None:
            turns = self._turns[point] = [
                (m, prefix[1] * point[0] % m, (1 << m) - 1)
                for family, prefix, _ in self.partial if family == "modular" for m in prefix[:1]
            ]
        window = self._window(high - low, LANE)[low]
        if not window:
            return [0] * len(turns)
        return [((inside := window & full) >> turn | inside << m - turn) & full for m, turn, full in turns]

    def _threshold(self, point, low, high):
        """Above the step only the last parameter matters, below it only the partial rule."""
        (_, t_low, t_high), (_, v_low, v_high), (_, bottom, top) = FAMILIES["threshold"][1]
        full = (1 << top - bottom + 1) - 1
        reached = min(max(point[0] - t_low + 1, 0), t_high - t_low + 1)
        above = [self._window(high - low, top - bottom + 1)[low - bottom]] * (v_high - v_low + 1)
        below = [full if low <= v <= high else 0 for v in range(v_low, v_high + 1)]
        return above * reached + below * (t_high - t_low + 1 - reached)

    def _gated(self, point, low, high):
        (_, t_low, t_high), (_, a_low, a_high), (_, bottom, top) = FAMILIES["gated"][1]
        x, y = point
        full = (1 << top - bottom + 1) - 1
        reached = min(max(y - t_low + 1, 0), t_high - t_low + 1)
        above = [full if low <= a * x <= high else 0 for a in range(a_low, a_high + 1)]
        bits = sum(1 << b - bottom for b in range(bottom, top + 1) if low <= b * x <= high)
        below = [bits] * (a_high - a_low + 1)
        return above * reached + below * (t_high - t_low + 1 - reached)

    def members(self, bitmap):
        """Rules in a bitmap, in lane order."""
        while bitmap:
            lowest = bitmap & -bitmap
            bitmap ^= lowest
            lane, offset = divmod(lowest.bit_length() - 1, LANE)
            family, prefix, bottom = self.partial[lane]
            yield family, (*prefix, bottom + offset)


def _products(parameters):
    """Every setting of the given (name, low, high) parameters, in order."""
    out = [()]
    for _, low, high in parameters:
        out = [done + (value,) for done in out for value in range(low, high + 1)]
    return out


@lru_cache(maxsize=None)
def _space(arity, families):
    return Space(arity, families)


def space_for(arity, families=None):
    """One shared Space per arity and family set within a process."""
    return _space(arity, tuple(sorted(FAMILIES if families is None else families)))
