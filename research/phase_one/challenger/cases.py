"""Controlled public cases for the limitation experiments.

Built here from the published families. The official generator is not used and not changed.
Unless a size is given, a law has the shape the official worlds have: 8 to 18 records on 3 to
10 inputs, tolerance 0 or 1 with noise inside it, and false records off by 4 to 11.
"""

import os
import random

from genesis.contract.families import (
    FAMILIES, domain_points, families_for, is_valid, predict,
)
from genesis.contract.packet import PACKET_SCHEMA, apply_op, full_limits, task_for


def _rng(*parts):
    """Seeded by the case's name and a salt. Evaluation uses the freeze commit as the salt."""
    return random.Random("|".join((os.environ.get("CHALLENGER_SALT", "debug"), *map(str, parts))))


def _reading(rng, rule, point, number, false=False):
    tolerance = rng.randint(0, 1)
    value = predict(*rule, point) + rng.randint(-tolerance, tolerance)
    if false:
        value = predict(*rule, point) + rng.choice((-1, 1)) * rng.randint(4, 11)
    return {"id": f"R{number:03d}", "law": "L01", "inputs": list(point), "value": value, "tolerance": tolerance}


def law_case(seed, faults, n=None, arity=None):
    """One law: its hidden rule, its records, and which of them are false."""
    rng = _rng("limits", seed)
    arity = arity or rng.choice((1, 2))
    family = rng.choice(families_for(arity))
    rule = None
    while rule is None or not is_valid(*rule):  # uniform over the family's valid settings
        rule = family, tuple(rng.randint(low, high) for _, low, high in FAMILIES[family][1])
    n = n or rng.randint(8, 18)
    points = rng.sample(domain_points(arity), rng.randint(3, 10))
    wrong = set(rng.sample(range(n), faults))
    records = [_reading(rng, rule, rng.choice(points), i + 1, i in wrong) for i in range(n)]
    return {"arity": arity, "rule": rule, "records": records,
            "false": {records[i]["id"] for i in wrong}, "source": {r["id"]: r["id"] for r in records}}


def with_copies(case, seed, copies):
    """Add one mistaken source whose single false reading arrives in several records."""
    rng = _rng("copies", seed, copies)
    point = tuple(rng.choice(case["records"])["inputs"])
    first = len(case["records"]) + 1
    reading = _reading(rng, case["rule"], point, first, false=True)
    added = [{**reading, "id": f"R{first + i:03d}"} for i in range(copies)]
    return {**case, "records": case["records"] + added,
            "false": case["false"] | {r["id"] for r in added},
            "source": {**case["source"], **{r["id"]: reading["id"] for r in added}}}


def derivations(seed, size, query_share=10):
    """A packet with size claims. Each derived claim rests on two or three earlier ones."""
    rng = _rng("derivations", seed, size)
    laws = [law_case(f"{seed}|{i}", faults=1, arity=1 + i % 2) for i in range(8)]
    records, values, claims = [], {}, []
    for i, law in enumerate(laws):
        for r in law["records"]:
            records.append({**r, "id": f"R{len(records) + 1:03d}", "law": f"L{i + 1:02d}"})
    for r in records:
        name = f"C{len(claims) + 1:05d}"
        claims.append({"id": name, "op": "reading", "derived_from": [r["id"]], "mentions": [], "value": r["value"]})
        values[name] = r["value"]
    while len(claims) < size:
        name = f"C{len(claims) + 1:05d}"
        op = rng.choice(("max", "min", "difference"))
        parents = rng.sample(sorted(values), 2 if op == "difference" else rng.choice((2, 3)))
        values[name] = apply_op(op, [values[p] for p in parents])
        claims.append({"id": name, "op": op, "derived_from": parents, "mentions": [], "value": values[name]})
    packet = {
        "schema": PACKET_SCHEMA, "task": task_for(FAMILIES), "limits": {},
        "laws": [{"id": f"L{i + 1:02d}", "arity": law["arity"]} for i, law in enumerate(laws)],
        "records": records, "claims": claims,
        "queries": rng.sample(sorted(values), size * query_share // 100),
    }
    packet["limits"] = full_limits(packet)
    return packet
