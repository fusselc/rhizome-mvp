"""Private oracle: exhaustive, deliberately plain evaluation of the published semantics.

It uses only the public packet. It shares no search code with the investigators, so
agreement between them is evidence about both. Never copied into the sandbox.
"""

from ..contract.families import FAMILIES, enumerate_family, families_for, predict, signature
from ..contract.packet import MAX_FAULTS


def disagreements(family, params, records):
    return frozenset(
        r["id"] for r in records if abs(r["value"] - predict(family, params, r["inputs"])) > r["tolerance"]
    )


def version_space(arity, records, allowed=FAMILIES, max_faults=MAX_FAULTS):
    """Every admissible (family, params) with the set of records it disagrees with."""
    admissible = {}
    for family in families_for(arity, allowed):
        for params in enumerate_family(family):
            misses = 0
            for r in records:
                if abs(r["value"] - predict(family, params, r["inputs"])) > r["tolerance"]:
                    misses += 1
                    if misses > max_faults:
                        break
            else:
                admissible[(family, params)] = disagreements(family, params, records)
    return admissible


def label(hits):
    """Three-valued label from one boolean per admissible rule."""
    if all(hits):
        return "contradictory"
    return "undetermined" if any(hits) else "consistent"


def claim_roots(packet):
    """claim id -> set of record ids reachable through derived_from."""
    claims = {c["id"]: c for c in packet["claims"]}
    memo = {}

    def roots(ref):
        if ref not in claims:
            return frozenset([ref])
        if ref not in memo:
            memo[ref] = frozenset().union(*(roots(p) for p in claims[ref]["derived_from"]))
        return memo[ref]

    return {cid: roots(cid) for cid in claims}


def claim_label(roots, law_of, spaces):
    """Laws vary independently, so the joint question splits into one per law."""
    touched = {law_of[r] for r in roots}
    hits = {law: [bool(v & roots) for v in spaces[law].values()] for law in touched}
    if any(all(h) for h in hits.values()):
        return "tainted"
    return "indeterminate" if any(any(h) for h in hits.values()) else "sound"


def analyse_law(arity, records, allowed=FAMILIES):
    space = version_space(arity, records, allowed)
    if not space:
        raise ValueError("no admissible rule: the packet breaks its own fault bound")
    classes = {}
    for family, params in sorted(space):
        classes.setdefault(signature(family, params), [family, list(params)])
    representative = next(iter(classes.values()))
    return space, {
        "status": "determined" if len(classes) == 1 else "underdetermined",
        "admissible_rules": len(space),
        "equivalence_classes": len(classes),
        "rule": {"family": representative[0], "params": representative[1]} if len(classes) == 1 else None,
    }


def analyse(packet):
    """Evidence-based reference answer for a validated packet."""
    by_law = {law["id"]: [] for law in packet["laws"]}
    for r in packet["records"]:
        by_law[r["law"]].append(r)
    law_of = {r["id"]: r["law"] for r in packet["records"]}
    allowed = packet["task"]["families"]
    spaces, laws, records = {}, {}, {}
    for law in packet["laws"]:
        spaces[law["id"]], laws[law["id"]] = analyse_law(law["arity"], by_law[law["id"]], allowed)
        for r in by_law[law["id"]]:
            records[r["id"]] = label([r["id"] in v for v in spaces[law["id"]].values()])
    roots = claim_roots(packet)
    claims = {
        cid: {"status": claim_label(roots[cid], law_of, spaces), "sources": sorted(roots[cid])}
        for cid in packet["queries"]
    }
    return {"laws": laws, "records": records, "claims": claims}
