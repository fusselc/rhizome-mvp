"""Reference answers from the official oracle, and random evidence streams."""

import random

from genesis.contract.families import (
    FAMILIES, domain_points, enumerate_family, families_for, predict, signature,
)
from genesis.contract.packet import PACKET_SCHEMA, full_limits, task_for, validate_packet
from genesis.oracle.version_space import label, version_space


def record(n, law, inputs, value, tolerance=0):
    return {"id": f"R{n:03d}", "law": law, "inputs": list(inputs), "value": value, "tolerance": tolerance}


def claim(n, op, parents, value):
    return {"id": f"C{n:03d}", "op": op, "derived_from": list(parents), "mentions": [], "value": value}


def packet(laws, records, claims=(), queries=()):
    """A validated packet with the full allowance. laws: {law id: arity}."""
    world = {
        "schema": PACKET_SCHEMA, "task": task_for(FAMILIES), "limits": {},
        "laws": [{"id": law, "arity": arity} for law, arity in laws.items()],
        "records": list(records), "claims": list(claims), "queries": list(queries),
    }
    world["limits"] = full_limits(world)
    return validate_packet(world)


def rec(n, inputs, value, tolerance=0, law="L01"):
    return record(n, law, inputs, value, tolerance)


def reference(arity, records, k=2, families=FAMILIES):
    """What report() must say, computed by the official oracle."""
    space = version_space(arity, records, families, k)
    if not space:
        return "empty", {}
    classes = {signature(*rule) for rule in space}
    status = "determined" if len(classes) == 1 else "underdetermined"
    return status, {r["id"]: label([r["id"] in missed for missed in space.values()]) for r in records}


def reference_touch(arity, records, ids, k=2, families=FAMILIES):
    hits = [bool(missed & set(ids)) for missed in version_space(arity, records, families, k).values()]
    return "all" if all(hits) else "some" if any(hits) else "none"


def random_records(seed, arity, n, faults, points=None):
    """Records of one random rule, some of them false by 4 to 11."""
    rng = random.Random(seed)
    family = rng.choice(families_for(arity))
    rule = rng.choice(list(enumerate_family(family)))
    pool = rng.sample(domain_points(arity), points) if points else domain_points(arity)
    bad = set(rng.sample(range(n), faults))
    out = []
    for i in range(n):
        x, tolerance = rng.choice(pool), rng.randint(0, 1)
        value = predict(family, rule, x) + rng.randint(-tolerance, tolerance)
        if i in bad:
            value += rng.choice((-1, 1)) * rng.randint(4, 11)
        out.append(rec(i + 1, x, value, tolerance))
    return out
