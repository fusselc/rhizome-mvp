"""Published hypothesis families: the closed, finite space every hidden rule comes from.

This module is public. It is copied into the investigator sandbox and is also used by
the private side, so it must never contain anything derived from a particular world.
"""

from itertools import product

# name -> (arity, ((parameter, low, high), ...)). Bounds are inclusive integers.
FAMILIES = {
    "affine": (1, (("a", -6, 6), ("b", -15, 15))),
    "quadratic": (1, (("a", -3, 3), ("b", -6, 6), ("c", -12, 12))),
    "modular": (1, (("m", 5, 11), ("a", 1, 10), ("b", 0, 10))),
    "threshold": (1, (("t", 1, 9), ("low", -10, 10), ("high", -10, 10))),
    "affine2": (2, (("a", -6, 6), ("b", -6, 6), ("c", -12, 12))),
    "gated": (2, (("t", 1, 5), ("a", -6, 6), ("b", -6, 6))),
}

FORMULAS = {
    "affine": "a*x + b",
    "quadratic": "a*x*x + b*x + c",
    "modular": "(a*x + b) mod m, with a < m and b < m",
    "threshold": "high if x >= t else low",
    "affine2": "a*x + b*y + c",
    "gated": "a*x if y >= t else b*x",
}

# arity -> inclusive integer range of each input
DOMAINS = {1: ((0, 9),), 2: ((0, 5), (0, 5))}


def families_for(arity, allowed=FAMILIES):
    return [name for name, (n, _) in FAMILIES.items() if n == arity and name in allowed]


def domain_points(arity):
    return list(product(*(range(lo, hi + 1) for lo, hi in DOMAINS[arity])))


def is_valid(family, params):
    """True when params is a member of the published family."""
    if family not in FAMILIES:
        return False
    spec = FAMILIES[family][1]
    if len(params) != len(spec):
        return False
    for value, (_, lo, hi) in zip(params, spec):
        if type(value) is not int or not lo <= value <= hi:
            return False
    if family == "modular":
        m, a, b = params
        return a < m and b < m
    return True


def predict(family, params, inputs):
    if family == "affine":
        a, b = params
        return a * inputs[0] + b
    if family == "quadratic":
        a, b, c = params
        x = inputs[0]
        return a * x * x + b * x + c
    if family == "modular":
        m, a, b = params
        return (a * inputs[0] + b) % m
    if family == "threshold":
        t, low, high = params
        return high if inputs[0] >= t else low
    if family == "affine2":
        a, b, c = params
        return a * inputs[0] + b * inputs[1] + c
    if family == "gated":
        t, a, b = params
        return a * inputs[0] if inputs[1] >= t else b * inputs[0]
    raise ValueError(f"unknown family {family!r}")


def enumerate_family(family):
    spec = FAMILIES[family][1]
    for params in product(*(range(lo, hi + 1) for _, lo, hi in spec)):
        if is_valid(family, params):
            yield params


def hypothesis_count(arity, allowed=FAMILIES):
    return sum(1 for f in families_for(arity, allowed) for _ in enumerate_family(f))


def signature(family, params):
    """Extensional meaning of a rule: its value at every point of the declared domain.

    Two rules are equivalent exactly when their signatures are equal, regardless of
    family or parameters.
    """
    arity = FAMILIES[family][0]
    return tuple(predict(family, params, point) for point in domain_points(arity))
