"""Kernel B: exhaustive minimal-subset consensus.

An admissible rule misses at most k records, so it agrees with every record of at least one
of any k + 1 disjoint groups. For each family we pick k + 1 disjoint groups that each pin
the rule down, solve each group for its rules, and verify the candidates against all
records, giving up on a candidate at its (k + 1)-th miss. Where the records cannot supply
enough groups, some parameters are enumerated and fewer records are needed per group.

Survivors are kept with their misses. A new record only filters them. A withdrawal can
bring rules back, so it discards them and the next question solves again.
"""

from itertools import product

from genesis.contract.families import FAMILIES, domain_points, families_for, is_valid, predict


def _between(low, high, step):
    """Integers p with low <= p * step <= high."""
    if step < 0:
        low, high, step = -high, -low, -step
    return range(-(-low // step), high // step + 1)


def _groups(records, size, count, fits):
    """Up to count disjoint groups of records that satisfy fits, chosen greedily."""
    pool, out = list(records), []
    while len(out) < count:
        group = _first_group(pool, size, fits)
        if group is None:
            return None
        out.append(group)
        pool = [r for r in pool if all(r is not g for g in group)]
    return out


def _first_group(pool, size, fits):
    by_point = {}
    for r in pool:
        by_point.setdefault(tuple(r["inputs"]), []).append(r)
    # Use up the most replicated inputs first, so that later groups can still be formed.
    points = sorted(by_point, key=lambda p: -len(by_point[p]))
    chosen = []

    def extend(start):
        if len(chosen) == size:
            return fits(chosen)
        for i in range(start, len(points)):
            chosen.append(points[i])
            if extend(i + 1):
                return True
            chosen.pop()
        return False

    return [by_point[p][0] for p in chosen] if extend(0) else None


def _spans(r):
    return range(r["value"] - r["tolerance"], r["value"] + r["tolerance"] + 1)


def _affine(group):
    (p, q) = group
    dx = p["inputs"][0] - q["inputs"][0]
    for u, v in product(_spans(p), _spans(q)):
        if (u - v) % dx == 0:
            a = (u - v) // dx
            yield a, u - a * p["inputs"][0]


def _quadratic(group):
    (x, y, z) = (r["inputs"][0] for r in group)
    for u, v, w in product(*map(_spans, group)):
        # Newton's divided differences; both must be whole for whole coefficients.
        if (v - u) % (y - x) or (w - v) % (z - y):
            continue
        first, second = (v - u) // (y - x), (w - v) // (z - y)
        if (second - first) % (z - x):
            continue
        a = (second - first) // (z - x)
        b = first - a * (x + y)
        yield a, b, u - a * x * x - b * x


def _cross(points):
    (x0, y0), (x1, y1), (x2, y2) = points
    return (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)


def _affine2(group):
    (x0, y0), (x1, y1), (x2, y2) = points = [r["inputs"] for r in group]
    det = _cross(points)
    for u, v, w in product(*map(_spans, group)):
        a = (v - u) * (y2 - y0) - (w - u) * (y1 - y0)
        b = (x1 - x0) * (w - u) - (x2 - x0) * (v - u)
        if a % det == 0 and b % det == 0:
            a, b = a // det, b // det
            yield a, b, u - a * x0 - b * y0


class Consensus:
    def __init__(self, arity, families=None):
        self.arity = arity
        self.families = families_for(arity, FAMILIES if families is None else families)
        self.live = {}
        self.known = None  # (k, {rule: set of missed record ids})

    def add(self, record):
        if record["id"] in self.live:
            raise ValueError(f"{record['id']} is already live")
        self.live[record["id"]] = record
        if self.known:
            k, rules = self.known
            point, value, tolerance, rid = record["inputs"], record["value"], record["tolerance"], record["id"]
            for rule in list(rules):
                if abs(predict(*rule, point) - value) > tolerance:
                    if len(rules[rule]) == k:
                        del rules[rule]
                    else:
                        rules[rule].add(rid)

    def retract(self, record):
        del self.live[record["id"]]
        self.known = None

    def admissible(self, k):
        if not self.known or self.known[0] != k:
            self.known = k, self._solve(list(self.live.values()), k)
        return self.known[1]

    def _solve(self, records, k):
        rows = [(r["id"], r["inputs"], r["value"], r["tolerance"]) for r in records]
        found = {}
        for family in self.families:
            for params in self._candidates(family, records, k):
                if not is_valid(family, params):
                    continue
                misses = set()
                for rid, point, value, tolerance in rows:
                    if abs(predict(family, params, point) - value) > tolerance:
                        misses.add(rid)
                        if len(misses) > k:
                            break
                else:
                    found[family, params] = misses
        return found

    def _candidates(self, family, records, k):
        return set(getattr(self, "_" + family)(records, k))

    def _last(self, family, prefix, usable, k, solve):
        """Values of one parameter from k + 1 records that determine it, else all of them."""
        if len(usable) > k:
            values = {v for r in usable[: k + 1] for v in solve(r)}
        else:
            values = range(FAMILIES[family][1][-1][1], FAMILIES[family][1][-1][2] + 1)
        return [(*prefix, v) for v in values]

    def _affine(self, records, k):
        groups = _groups(records, 2, k + 1, lambda p: True)
        if groups:
            return [rule for g in groups for rule in _affine(g)]
        (_, low, high), _ = FAMILIES["affine"][1]
        return [
            rule
            for a in range(low, high + 1)
            for rule in self._last("affine", (a,), records, k,
                                   lambda r, a=a: (v - a * r["inputs"][0] for v in _spans(r)))
        ]

    def _quadratic(self, records, k):
        groups = _groups(records, 3, k + 1, lambda p: True)
        if groups:
            return [rule for g in groups for rule in _quadratic(g)]
        (_, a_low, a_high), (_, b_low, b_high), _ = FAMILIES["quadratic"][1]
        pairs = _groups(records, 2, k + 1, lambda p: True)
        out = []
        for a in range(a_low, a_high + 1):
            if pairs:  # with a fixed, the rest is a line
                for g in pairs:
                    bent = [{**r, "value": r["value"] - a * r["inputs"][0] ** 2} for r in g]
                    out += [(a, *rule) for rule in _affine(bent)]
                continue
            for b in range(b_low, b_high + 1):
                out += self._last("quadratic", (a, b), records, k, lambda r, a=a, b=b: (
                    v - a * r["inputs"][0] ** 2 - b * r["inputs"][0] for v in _spans(r)))
        return out

    def _modular(self, records, k):
        (_, m_low, m_high), (_, a_low, a_high), _ = FAMILIES["modular"][1]
        return [
            rule
            for m in range(m_low, m_high + 1)
            for a in range(a_low, min(a_high, m - 1) + 1)
            for rule in self._last("modular", (m, a), records, k, lambda r, m=m, a=a: (
                (v - a * r["inputs"][0]) % m for v in _spans(r) if 0 <= v < m))
        ]

    def _threshold(self, records, k):
        """For a fixed step the two levels are separate one-parameter problems."""
        (_, t_low, t_high), (_, v_low, v_high), _ = FAMILIES["threshold"][1]
        out = []
        for t in range(t_low, t_high + 1):
            below = [r for r in records if r["inputs"][0] < t]
            above = [r for r in records if r["inputs"][0] >= t]
            lows = self._level(below, k, v_low, v_high)
            highs = self._level(above, k, v_low, v_high)
            out += [(t, low, high) for low in lows for high in highs]
        return out

    @staticmethod
    def _level(rows, k, low, high):
        if len(rows) > k:
            return {v for r in rows[: k + 1] for v in _spans(r)}
        return range(low, high + 1)

    def _affine2(self, records, k):
        groups = _groups(records, 3, k + 1, lambda p: _cross(p) != 0)
        if groups:
            return [rule for g in groups for rule in _affine2(g)]
        (_, a_low, a_high), (_, b_low, b_high), _ = FAMILIES["affine2"][1]
        return [
            rule
            for a in range(a_low, a_high + 1)
            for b in range(b_low, b_high + 1)
            for rule in self._last("affine2", (a, b), records, k, lambda r, a=a, b=b: (
                v - a * r["inputs"][0] - b * r["inputs"][1] for v in _spans(r)))
        ]

    def _gated(self, records, k):
        (_, t_low, t_high), (_, a_low, a_high), (_, b_low, b_high) = FAMILIES["gated"][1]
        out = []
        for t in range(t_low, t_high + 1):
            above = [r for r in records if r["inputs"][1] >= t and r["inputs"][0]]
            below = [r for r in records if r["inputs"][1] < t and r["inputs"][0]]
            firsts = self._slope(above, k, a_low, a_high)
            seconds = self._slope(below, k, b_low, b_high)
            out += [(t, a, b) for a in firsts for b in seconds]
        return out

    @staticmethod
    def _slope(rows, k, low, high):
        if len(rows) > k:
            return {s for r in rows[: k + 1]
                    for s in _between(r["value"] - r["tolerance"], r["value"] + r["tolerance"], r["inputs"][0])}
        return range(low, high + 1)

    def report(self, k):
        rules = self.admissible(k)
        if not rules:
            return "empty", [], {}
        counts = dict.fromkeys(self.live, 0)
        for misses in rules.values():
            for rid in misses:
                counts[rid] += 1
        labels = {
            rid: "consistent" if not c else "contradictory" if c == len(rules) else "undetermined"
            for rid, c in counts.items()
        }
        first, *rest = rules
        points = domain_points(self.arity)
        values = [predict(*first, p) for p in points]
        for rule in rest:
            if any(predict(*rule, p) != v for p, v in zip(points, values)):
                return "underdetermined", [first, rule], labels
        return "determined", [first], labels

    def touch(self, record_ids, k):
        ids = set(record_ids)
        hits = [not ids.isdisjoint(misses) for misses in self.admissible(k).values()]
        return "all" if all(hits) else "some" if any(hits) else "none"
