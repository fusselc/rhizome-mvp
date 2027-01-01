"""Public revision fixtures and their evaluator. Never imported by investigators.

The claim DAG stays fixed. A missing reading suspends every query that needs
it, even if an identical reading is available under another ID. These live
sets are scenarios, outside the original Genesis packet benchmark.
"""

from copy import deepcopy
from dataclasses import dataclass
from itertools import count

from genesis.contract.answer import validate_answer
from genesis.contract.codec import ContractError
from genesis.contract.families import signature
from genesis.oracle.version_space import claim_label, claim_roots, label, version_space


def events(packet):
    """Yield independent snapshots in public packet order, appending each copy."""
    rows = packet["records"]
    roots = claim_roots(packet)
    queried = set().union(*(roots[q] for q in packet["queries"]))
    first = {}
    for row in sorted(rows, key=lambda r: r["id"]):
        if row["id"] in queried:
            first.setdefault(row["law"], row)

    occupied = {r["id"] for r in rows}
    fresh = (rid for i in count(1) if (rid := f"R{i:03}") not in occupied)
    yield "initial", deepcopy(rows)
    for law in sorted(first):
        source = first[law]
        copy = {**source, "id": next(fresh)}
        yield "add", deepcopy(rows + [{**copy, "value": source["value"] + 1000}])
        yield "correct", deepcopy(rows + [copy])
        yield "withdraw", deepcopy([r for r in rows if r["id"] != source["id"]] + [copy])
        yield "reinstate", deepcopy(rows + [copy])
        yield "withdraw_copy", deepcopy(rows)


@dataclass(frozen=True)
class Reference:
    packet: dict
    parents: dict
    roots: dict
    spaces: dict
    laws: dict
    records: dict
    claims: dict


def reference(packet, snapshots):
    """Exhaust every changed law from scratch, then rederive all dependents."""
    task = packet["task"]
    parents = {c["id"]: c["derived_from"] for c in packet["claims"]}
    roots = claim_roots(packet)
    prior, spaces, laws = {}, {}, {}
    result = []
    for _, rows in snapshots:
        by_law = {law["id"]: [] for law in packet["laws"]}
        law_of = {r["id"]: r["law"] for r in rows}
        for row in rows:
            by_law[row["law"]].append(row)
        for law in packet["laws"]:
            lid = law["id"]
            if by_law[lid] == prior.get(lid):
                continue
            space = version_space(law["arity"], by_law[lid], task["families"], task["max_faults_per_law"])
            spaces[lid] = space
            meanings = {signature(*rule) for rule in space}
            laws[lid] = ("unresolved" if not space else
                         "determined" if len(meanings) == 1 else "underdetermined")
        prior = by_law
        records = {
            rid: label([rid in misses for misses in spaces[lid].values()]) if spaces[lid] else "unresolved"
            for rid, lid in law_of.items()
        }
        claims = {}
        for q in packet["queries"]:
            if any(r not in law_of or not spaces[law_of[r]] for r in roots[q]):
                claims[q] = "unresolved"
            else:
                claims[q] = claim_label(roots[q], law_of, spaces)
        result.append(Reference({**packet, "records": rows}, parents, roots,
                                spaces.copy(), laws.copy(), records, claims))
    return result


def _rule(rule):
    return rule["family"], tuple(rule["params"])


def _decisions(answer):
    """Compare verdicts by meaning. Equivalent aliases and witness changes are harmless."""
    if answer is None:
        return {}
    decisions = {**answer["records"], **{q: c["status"] for q, c in answer["claims"].items()}}
    for lid, entry in answer["laws"].items():
        decisions[lid] = signature(*_rule(entry["rule"])) if entry["status"] == "determined" else entry["status"]
    return {key: value for key, value in decisions.items() if value != "unresolved"}


def _valid_law(ref, lid, entry):
    if entry["status"] != ref.laws[lid]:
        return False
    if entry["status"] == "determined":
        return _rule(entry["rule"]) in ref.spaces[lid]
    a, b = map(_rule, entry["witnesses"])
    return a in ref.spaces[lid] and b in ref.spaces[lid] and signature(*a) != signature(*b)


def _exact(ref, q, paths):
    return paths.keys() == ref.roots[q] and all(
        len(path) >= 2 and path[0] == q and path[-1] == rid
        and all(b in ref.parents.get(a, ()) for a, b in zip(path, path[1:]))
        for rid, path in paths.items()
    )


def assess(ref, answer, withdrawn, previous):
    """Count incorrect items, eligible abstentions and queries with complete proofs.

    An invalid answer costs one structural error and gets no credit. A bad
    withdrawal list costs one error. The runner checks the chosen work cap.
    """
    suspended = {q for q in ref.claims if not ref.roots[q] <= ref.records.keys()}
    counts = dict(q=0, n=len(ref.claims), eligible=sum(s != "unresolved" for s in ref.claims.values()),
                  wrong=0, missing=0, withdrawn=len(withdrawn) if isinstance(withdrawn, list) else 0,
                  inconsistent=sum(not space for space in ref.spaces.values()), suspended=len(suspended))
    try:
        validate_answer(ref.packet, answer)
    except ContractError:
        counts["wrong"] = 1
        return counts

    now = _decisions(answer)
    expected = sorted(k for k, v in _decisions(previous).items() if now.get(k) != v)
    counts["wrong"] += withdrawn != expected
    for lid, entry in answer["laws"].items():
        if entry["status"] == "unresolved":
            counts["missing"] += ref.laws[lid] != "unresolved"
        else:
            counts["wrong"] += not _valid_law(ref, lid, entry)
    for rid, status in answer["records"].items():
        if status == "unresolved":
            counts["missing"] += ref.records[rid] != "unresolved"
        else:
            counts["wrong"] += status != ref.records[rid]
    for q, entry in answer["claims"].items():
        paths = entry["sources"]
        exact = q not in suspended and _exact(ref, q, paths)
        if entry["status"] == "unresolved":
            counts["missing"] += ref.claims[q] != "unresolved"
            counts["wrong"] += bool(paths) and not exact
        elif exact and entry["status"] == ref.claims[q]:
            counts["q"] += 1
        else:
            counts["wrong"] += 1
    return counts
