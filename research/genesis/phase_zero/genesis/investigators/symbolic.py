"""Symbolic baseline: finite-domain constraint solving by interval propagation and splitting."""

from itertools import product

from ..contract.families import FAMILIES, families_for, is_valid
from .common import MAX_FAULTS, assemble, run_laws


def _scaled(interval, k):
    lo, hi = interval[0] * k, interval[1] * k
    return (lo, hi) if k >= 0 else (hi, lo)


def _hull(first, second):
    return min(first[0], second[0]), max(first[1], second[1])


def value_range(family, box, inputs):
    """Interval guaranteed to contain the value of every rule in the box."""
    x = inputs[0]
    if family in ("affine", "quadratic", "affine2"):
        factors = {"affine": (x, 1), "quadratic": (x * x, x, 1), "affine2": (*inputs, 1)}[family]
        parts = [_scaled(interval, k) for interval, k in zip(box, factors)]
        return sum(p[0] for p in parts), sum(p[1] for p in parts)
    if family == "modular":
        (m, m_hi), (a, a_hi), (b, b_hi) = box
        if m == m_hi and a == a_hi:
            start = (a * x + b) % m
            if start + b_hi - b < m:
                return start, start + b_hi - b
        return 0, m_hi - 1
    (t_lo, t_hi), first, second = box
    if family == "threshold":
        position, below, above = x, first, second
    else:
        position, below, above = inputs[1], _scaled(second, x), _scaled(first, x)
    if position >= t_hi:
        return above
    if position < t_lo:
        return below
    return _hull(below, above)


def _split(family, box):
    """Halve one parameter: structure first for piecewise families, else the widest."""
    if family in ("affine", "quadratic", "affine2"):
        i = max(range(len(box)), key=lambda j: box[j][1] - box[j][0])
    else:
        i = next(j for j, (lo, hi) in enumerate(box) if lo < hi)
    lo, hi = box[i]
    mid = (lo + hi) // 2
    return box[:i] + ((lo, mid),) + box[i + 1 :], box[:i] + ((mid + 1, hi),) + box[i + 1 :]


def _search(arity, records, result, meter):
    for family in families_for(arity):
        start = tuple((lo, hi) for _, lo, hi in FAMILIES[family][1])
        stack = [(start, records, frozenset())]
        while stack:
            box, open_records, misses = stack.pop()
            if family == "modular" and (box[1][0] >= box[0][1] or box[2][0] >= box[0][1]):
                continue  # a < m and b < m cannot hold anywhere in this box
            undecided = []
            for r in open_records:
                meter.charge()
                lo, hi = value_range(family, box, r["inputs"])
                want_lo, want_hi = r["value"] - r["tolerance"], r["value"] + r["tolerance"]
                if hi < want_lo or lo > want_hi:
                    misses |= {r["id"]}
                    if len(misses) > MAX_FAULTS:
                        break
                elif not (want_lo <= lo and hi <= want_hi):
                    undecided.append(r)
            if len(misses) > MAX_FAULTS:
                continue
            if undecided:
                stack.extend((half, undecided, misses) for half in _split(family, box))
                continue
            for params in product(*(range(lo, hi + 1) for lo, hi in box)):
                if is_valid(family, params):
                    result.found[(family, params)] = misses


def _trace(packet):
    """Fixpoint of: source(C, R) if derived(C, R); source(C, R) if derived(C, D), source(D, R)."""
    parents = {c["id"]: c["derived_from"] for c in sorted(packet["claims"], key=lambda c: c["id"])}
    facts = {cid: {} for cid in parents}  # claim -> {record: next step towards it}
    changed = True
    while changed:
        changed = False
        for cid, refs in parents.items():
            for ref in refs:
                for record in facts[ref] if ref in facts else (ref,):
                    if record not in facts[cid]:
                        facts[cid][record] = ref
                        changed = True
    chains = {}
    for cid in packet["queries"]:
        chains[cid] = {}
        for record in facts[cid]:
            chain = [cid]
            while chain[-1] != record:
                chain.append(facts[chain[-1]][record])
            chains[cid][record] = chain
    return chains


def solve(packet):
    results, meter = run_laws(packet, sorted(law["id"] for law in packet["laws"]), _search)
    return assemble(packet, results, _trace(packet), meter)
