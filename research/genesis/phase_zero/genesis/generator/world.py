"""World generator: one seed in, one public packet and one private truth artifact out.

How a law is made, and why it leaves so little to guess from:

  1. Rule family, record count, inputs, tolerances and fault positions are drawn first.
  2. DRAWS sets of hidden values are drawn for that fixed design. The design is kept only
     if at least EACH of them make the law determined and at least EACH underdetermined.
     One that allows both outcomes too rarely is nudged towards balance for up to RESTART
     tries. One that never does is replaced.
  3. A separate coin says which of the two is published.

Nothing in steps 1 and 2 depends on the coin, so every public field except `value` is
statistically independent of the answer by construction. The values are not: they are the
evidence. genesis.controls measures what simple statistics of them still give away.
"""

from ..contract.codec import dumps, sha256
from ..contract.families import FAMILIES, domain_points, enumerate_family, predict
from ..contract.packet import MAX_FAULTS, PACKET_SCHEMA, apply_op, task_for, validate_packet
from ..oracle.version_space import analyse
from ..private.config import LAWS, MAX_DESIGNS, make_config, validate_config
from ..private.truth import FAULT_GAP, TRUTH_SCHEMA, limits_for
from .drbg import DRBG
from .space import rule_space

DRAWS, EACH = 40, 10
RESTART = 60


class GenerationError(RuntimeError):
    """These settings and this seed do not give a world, or not within the designs allowed."""


def _design(rng, arity, faults, config):
    """Everything about a law's records except their values."""
    count = rng.between(*config["records"])
    points = rng.sample(domain_points(arity), min(rng.between(*config["inputs"]), count))
    points = rng.shuffled(points + [rng.choice(points) for _ in range(count - len(points))])
    tolerances = [int(rng.below(100) < config["noisy_percent"]) for _ in points]
    return points, tolerances, set(rng.sample(range(count), faults))


def _nudged(rng, design, config):
    """The same design with one record moved to another input, or two records swapped."""
    points, tolerances, faults = list(design[0]), list(design[1]), design[2]
    i, j = rng.below(len(points)), rng.below(len(points))
    move = rng.below(4)
    if move == 0:
        tolerances[i], tolerances[j] = tolerances[j], tolerances[i]
    elif move == 1:
        points[i] = rng.choice(domain_points(len(points[i])))
    else:
        points[i] = points[j]
    low, high = config["inputs"]
    if not min(low, len(points)) <= len(set(points)) <= high:
        return design
    return points, tolerances, faults


def _values(rng, family, params, design):
    """Noise is at most the stated tolerance. Injected faults are always beyond it."""
    rows = []
    for i, (point, tolerance) in enumerate(zip(design[0], design[1])):
        injected = i in design[2]
        if injected:
            offset = rng.between(*FAULT_GAP) * rng.choice((-1, 1))
        else:
            offset = rng.between(-tolerance, tolerance)
        rows.append(
            {
                "inputs": list(point),
                "value": predict(family, params, point) + offset,
                "tolerance": tolerance,
                "offset": offset,
                "injected": injected,
            }
        )
    return rows


def _outcomes(rng, family, members, space, design):
    """DRAWS sets of values for one design, sorted by whether they leave the law open."""
    found = {True: [], False: []}
    for _ in range(DRAWS):
        params = rng.choice(members)
        rows = _values(rng, family, params, design)
        is_open = not space.is_determined([(tuple(r["inputs"]), r["value"], r["tolerance"]) for r in rows])
        found[is_open].append((params, rows))
    return found


def _make_law(rng, family, wants_open, fault_percent, config, stop=MAX_DESIGNS):
    arity = FAMILIES[family][0]
    members = list(enumerate_family(family))
    space = rule_space(arity, tuple(config["families"]))
    faults = sum(rng.below(100) < fault_percent for _ in range(MAX_FAULTS))
    design, best, started = None, 0, 0
    for tried in range(min(stop, MAX_DESIGNS)):
        fresh = best == 0 or tried - started >= RESTART
        candidate = _design(rng, arity, faults, config) if fresh else _nudged(rng, design, config)
        found = _outcomes(rng, family, members, space, candidate)
        balance = min(len(found[True]), len(found[False]))
        if balance >= EACH:
            params, rows = found[wants_open][0]
            hidden = {"rule": {"family": family, "params": list(params)}, "faults": faults, "designs": tried + 1}
            return {"arity": arity, "rows": rows, "hidden": hidden}
        if fresh:
            started = tried
        if fresh or balance >= best:
            design, best = candidate, balance
    raise GenerationError(f"no design allows both outcomes for family {family} within {min(stop, MAX_DESIGNS)} tries")


def _make_claims(rng, records, config):
    """Layered claims. Built from public values only, without looking at the truth."""
    values = {}
    claims = []
    law_of = {}
    low, high = config["fan_in"]
    ops = ("sum", "difference", "max", "min") if low == 2 else ("sum", "max", "min")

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
    for size in config["layers"]:
        below = layers[-1]
        older = [k for layer in layers for k in layer]
        layer = []
        for _ in range(size):
            first = rng.choice(below)
            op = rng.choice(ops)
            wanted = 2 if op == "difference" else rng.between(low, high)
            pool = [k for k in older if k != first]
            if rng.below(2):  # half of the claims stay close to one law, if it has enough
                near = [k for k in pool if law_of[k] & law_of[first]]
                pool = near if len(near) >= wanted - 1 else pool
            parents = rng.shuffled([first] + rng.sample(pool, wanted - 1))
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


def generate(seed, config=None, stop_after=None):
    """Return (packet, truth) as plain objects. Pure function of its arguments.

    stop_after: law id -> the most designs to try for that law. Used to rebuild a world
    whose search lengths are on record: the same world comes out if the record is true,
    and the search cannot run on past it if the record or the settings are not.
    """
    config = validate_config(config or make_config())
    stop_after = stop_after or {}
    root = DRBG(seed)
    # Shares of open laws and of faults vary by world, so no fixed count can be exploited.
    mix = root.fork("mix")
    open_percent, fault_percent = mix.between(*config["open_percent"]), mix.between(*config["fault_percent"])
    laws = []
    for n in range(1, LAWS + 1):
        wants_open = root.fork(f"status-{n}").below(100) < open_percent
        rng = root.fork(f"law-{n}")
        stop = stop_after.get(f"L{n:02d}", MAX_DESIGNS)
        law = _make_law(rng, rng.choice(config["families"]), wants_open, fault_percent, config, stop)
        laws.append({**law, "id": f"L{n:02d}", "open": wants_open})

    pairs = root.fork("records").shuffled([(law, row) for law in laws for row in law["rows"]])
    records, record_truth = [], {}
    for n, (law, row) in enumerate(pairs, 1):
        rid = f"R{n:03d}"
        records.append({"id": rid, "law": law["id"], **{k: row[k] for k in ("inputs", "value", "tolerance")}})
        record_truth[rid] = {"injected": row["injected"], "offset": row["offset"]}
    claims, queries = _make_claims(root.fork("claims"), records, config)

    packet = {
        "schema": PACKET_SCHEMA,
        "task": task_for(config["families"]),
        "limits": {},
        "laws": [{"id": law["id"], "arity": law["arity"]} for law in laws],
        "records": records,
        "claims": claims,
        "queries": queries,
    }
    packet["limits"] = limits_for(packet, config)
    validate_packet(packet)
    reference = analyse(packet)
    for law in laws:
        if (reference["laws"][law["id"]]["status"] == "underdetermined") != law["open"]:
            raise GenerationError(f"{law['id']}: the oracle disagrees with the generator's status check")
    truth = {
        "schema": TRUTH_SCHEMA,
        "seed": seed,
        "config": config,
        "canary": f"{root.fork('canary').bits64():016x}{root.fork('canary-2').bits64():016x}",
        "packet_sha256": sha256(dumps(packet)),
        "hidden_laws": {law["id"]: law["hidden"] for law in laws},
        "hidden_records": record_truth,
        "reference": reference,
    }
    return packet, truth
