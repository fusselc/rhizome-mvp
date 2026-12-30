"""World generator: one seed in, one public packet and one private truth artifact out."""

from ..contract.codec import dumps, sha256
from ..contract.families import (
    FAMILIES,
    domain_points,
    enumerate_family,
    hypothesis_count,
    predict,
)
from ..contract.packet import MAX_FAULTS, PACKET_SCHEMA, TASK, apply_op, validate_packet
from ..oracle.version_space import analyse, analyse_law, label
from .drbg import DRBG

TRUTH_SCHEMA = "genesis.truth/1"

RECORDS_PER_LAW = 18  # identical for every law, so the count never hints at the category
FAULT_GAP = (4, 11)  # distance of an injected contradiction from the true value
MAX_ATTEMPTS = 5000

# Every world holds each category twice; which law gets which is private.
CATEGORIES = ("clear", "clear_with_faults", "open", "open_with_fault") * 2

SECOND_LEVEL, THIRD_LEVEL, FOURTH_LEVEL = 24, 12, 6


def _observe(rng, family, params, points, faults):
    """Records for one law. Noise is at most the stated tolerance; faults exceed it."""
    faulty = set(rng.sample(range(len(points)), faults))
    rows = []
    for i, point in enumerate(points):
        true_value = predict(family, params, point)
        tolerance = rng.below(2)
        if i in faulty:
            offset = rng.between(*FAULT_GAP) * rng.choice((-1, 1))
        else:
            offset = rng.between(-tolerance, tolerance)
        rows.append(
            {
                "id": i,
                "inputs": list(point),
                "value": true_value + offset,
                "tolerance": tolerance,
                "offset": offset,
                "injected": i in faulty,
            }
        )
    return rows


def _points(rng, arity, category):
    domain = domain_points(arity)
    if category.startswith("clear"):
        return [rng.choice(domain) for _ in range(RECORDS_PER_LAW)]
    few = rng.sample(domain, rng.between(2, 4))
    if category == "open":
        return [rng.choice(few) for _ in range(RECORDS_PER_LAW)]
    # One input is seen exactly twice; if one of those two is the fault, nobody can tell which.
    pair, rest = few[0], few[1:]
    return [pair, pair] + [rng.choice(rest) for _ in range(RECORDS_PER_LAW - 2)]


def _make_law(rng, category):
    """Draw a law of the requested category.

    The family is fixed before the retry loop, so rejection cannot skew which families
    appear. Only parameters, inputs and noise are redrawn.
    """
    family = rng.choice(sorted(FAMILIES))
    arity = FAMILIES[family][0]
    members = list(enumerate_family(family))
    for attempt in range(1, MAX_ATTEMPTS + 1):
        params = rng.choice(members)
        faults = {"clear_with_faults": rng.between(1, MAX_FAULTS), "open_with_fault": 1}.get(category, 0)
        rows = _observe(rng, family, params, _points(rng, arity, category), faults)
        space, summary = analyse_law(arity, rows)
        wanted = "determined" if category.startswith("clear") else "underdetermined"
        if summary["status"] != wanted:
            continue
        if category == "open_with_fault":
            fault = next(r["id"] for r in rows if r["injected"])
            if label([fault in v for v in space.values()]) != "undetermined":
                continue
        return {
            "category": category,
            "arity": arity,
            "rule": {"family": family, "params": list(params)},
            "rows": rows,
            "attempts": attempt,
        }
    raise RuntimeError(f"no {category} law found for family {family}")


def _make_claims(rng, records):
    """Layered claims. Built from public values only, without looking at the truth."""
    values = {}
    claims = []
    law_of = {}

    def add(op, parents, laws):
        key = len(claims)
        source = [records[p]["value"] for p in parents] if op == "reading" else [values[p] for p in parents]
        values[key] = apply_op(op, source)
        law_of[key] = laws
        claims.append({"id": key, "op": op, "derived_from": parents, "value": values[key]})
        return key

    readings = [
        add("reading", [i], {records[i]["law"]}) for i in rng.sample(range(len(records)), len(records) // 2)
    ]
    layers = [readings]
    for size in (SECOND_LEVEL, THIRD_LEVEL, FOURTH_LEVEL):
        below = layers[-1]
        older = [k for layer in layers for k in layer]
        layer = []
        for _ in range(size):
            first = rng.choice(below)
            op = rng.choice(("sum", "difference", "max", "min"))
            wanted = 2 if op == "difference" else rng.between(2, 3)
            pool = [k for k in older if k != first]
            if rng.below(2):  # half of the claims stay close to one law
                pool = [k for k in pool if law_of[k] & law_of[first]] or pool
            parents = rng.shuffled([first] + rng.sample(pool, wanted - 1))
            if len(parents) < 2:
                op, parents = "sum", [first, rng.choice([k for k in older if k != first])]
            layer.append(add(op, parents, set().union(*(law_of[p] for p in parents))))
        layers.append(layer)

    order = rng.shuffled(range(len(claims)))
    names = {key: f"C{n:03d}" for n, key in enumerate(order, 1)}
    public = []
    for key in order:
        c = claims[key]
        parents = [records[p]["id"] if c["op"] == "reading" else names[p] for p in c["derived_from"]]
        others = [k for k in range(len(claims)) if k != key]
        public.append(
            {
                "id": names[key],
                "op": c["op"],
                "derived_from": parents,
                "mentions": sorted(names[k] for k in rng.sample(others, rng.below(3))),
                "value": c["value"],
            }
        )
    queries = sorted(c["id"] for c in public if c["op"] != "reading")
    return public, queries


def generate(seed, work_percent=100):
    """Return (packet, truth) as plain objects. Pure function of its arguments."""
    root = DRBG(seed)
    laws = []
    for n, category in enumerate(root.fork("order").shuffled(CATEGORIES), 1):
        law = _make_law(root.fork(f"law-{n}"), category)
        law["id"] = f"L{n:02d}"
        laws.append(law)

    pairs = root.fork("records").shuffled([(law, row) for law in laws for row in law["rows"]])
    records, record_truth = [], {}
    for n, (law, row) in enumerate(pairs, 1):
        rid = f"R{n:03d}"
        records.append(
            {
                "id": rid,
                "law": law["id"],
                "inputs": row["inputs"],
                "value": row["value"],
                "tolerance": row["tolerance"],
            }
        )
        record_truth[rid] = {"injected": row["injected"], "offset": row["offset"]}
    claims, queries = _make_claims(root.fork("claims"), records)

    # 100 percent is what a naive scan of every rule against every record would need.
    exhaustive = sum(RECORDS_PER_LAW * hypothesis_count(law["arity"]) for law in laws)
    packet = {
        "schema": PACKET_SCHEMA,
        "task": TASK,
        "limits": {"work_units": exhaustive * work_percent // 100},
        "laws": [{"id": law["id"], "arity": law["arity"]} for law in laws],
        "records": records,
        "claims": claims,
        "queries": queries,
    }
    validate_packet(packet)
    truth = {
        "schema": TRUTH_SCHEMA,
        "seed": seed,
        "work_percent": work_percent,
        "canary": f"{root.fork('canary').bits64():016x}{root.fork('canary-2').bits64():016x}",
        "packet_sha256": sha256(dumps(packet)),
        "hidden_laws": {
            law["id"]: {"category": law["category"], "rule": law["rule"], "attempts": law["attempts"]}
            for law in laws
        },
        "hidden_records": record_truth,
        "reference": analyse(packet),
    }
    return packet, truth
