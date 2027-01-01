"""Public observation packet: task definition and strict validation."""

import re

from .codec import ContractError
from .families import DOMAINS, FAMILIES, FORMULAS, families_for, hypothesis_count

PACKET_SCHEMA = "genesis.packet/2"
MAX_FAULTS = 2  # published upper bound on contradictory records per law

# Every registered system. A run counts only if it holds exactly these.
SYSTEMS = ("table", "table_conflict", "symbolic", "graph", "graph_degree", "rhizome", "rhizome_shuffled")

OPS = ("reading", "sum", "difference", "max", "min")
WORK_KINDS = ("inference", "traversal")

_COMMON_TASK = {
    "domains": {str(arity): [list(r) for r in ranges] for arity, ranges in DOMAINS.items()},
    "max_faults_per_law": MAX_FAULTS,
    "semantics": [
        "Each law is one unknown rule drawn from the published families of its arity.",
        "A record agrees with a rule when |value - rule(inputs)| <= tolerance; that gap is noise.",
        "At most max_faults_per_law records of a law disagree with its true rule.",
        "A rule is admissible when at most max_faults_per_law records of its law disagree with it.",
        "Law: 'determined' if all admissible rules agree on the whole domain (give any one of them); "
        "'underdetermined' otherwise (give two admissible rules that differ somewhere on the domain).",
        "Record: 'contradictory' if it disagrees with every admissible rule, 'consistent' if it "
        "disagrees with none, 'undetermined' otherwise.",
        "Claim sources: every record reachable through derived_from links, each with one valid chain "
        "from the claim to that record. 'mentions' links carry no evidence.",
        "Claim: 'tainted' if every joint choice of admissible rules makes at least one source record "
        "disagree, 'sound' if no choice does, 'indeterminate' otherwise.",
        "'unresolved' is always allowed and means the system did not finish.",
        "Inference work: one unit for each check of one record against one rule or group of rules.",
        "Traversal work: one unit for each derived_from link followed, each known source carried "
        "across a link, and each pair of records compared to weigh the edge between them.",
        "An answer that reports more work than limits allows is void.",
    ],
}


def task_for(families):
    """The published task when hidden rules come only from the named families."""
    return {
        "families": {
            name: {
                "arity": FAMILIES[name][0],
                "formula": FORMULAS[name],
                "params": [[p, lo, hi] for p, lo, hi in FAMILIES[name][1]],
            }
            for name in sorted(families)
        },
        **_COMMON_TASK,
    }


TASK = task_for(FAMILIES)


def full_limits(packet):
    """The 100 percent allowance, from public counts only.

    Inference: every rule against every record of its law. Traversal: every derived_from
    link once per query and once more to prepare, plus every pair of records within a law.
    """
    count = {law["id"]: 0 for law in packet["laws"]}
    for r in packet["records"]:
        count[r["law"]] += 1
    links = sum(len(c["derived_from"]) for c in packet["claims"])
    names = packet["task"]["families"]
    return {
        "inference": sum(count[law["id"]] * hypothesis_count(law["arity"], names) for law in packet["laws"]),
        "traversal": links * (len(packet["queries"]) + 1) + sum(n * (n - 1) // 2 for n in count.values()),
    }


_ID = {"L": re.compile(r"L\d{2,4}\Z"), "R": re.compile(r"R\d{3,5}\Z"), "C": re.compile(r"C\d{3,5}\Z")}


def _keys(obj, expected, where):
    if not isinstance(obj, dict) or set(obj) != set(expected):
        found = sorted(obj) if isinstance(obj, dict) else type(obj).__name__
        raise ContractError(f"{where}: expected keys {sorted(expected)}, found {found}")


def _int(value, where, lo=None, hi=None):
    if type(value) is not int:
        raise ContractError(f"{where}: expected an integer")
    if (lo is not None and value < lo) or (hi is not None and value > hi):
        raise ContractError(f"{where}: {value} is out of range")


def _list(value, where):
    if not isinstance(value, list):
        raise ContractError(f"{where}: expected a list")
    return value


def _new_id(value, kind, seen):
    if not isinstance(value, str) or not _ID[kind].match(value):
        raise ContractError(f"bad {kind} id {value!r}")
    if value in seen:
        raise ContractError(f"duplicate id {value}")
    seen.add(value)


def apply_op(op, values):
    if op == "reading":
        return values[0]
    if op == "sum":
        return sum(values)
    if op == "difference":
        return values[0] - values[1]
    return max(values) if op == "max" else min(values)


def validate_packet(packet):
    """Raise ContractError unless packet is well formed. Unknown keys are rejected."""
    _keys(packet, ("schema", "task", "limits", "laws", "records", "claims", "queries"), "packet")
    if packet["schema"] != PACKET_SCHEMA:
        raise ContractError("unsupported packet schema")
    families = packet["task"].get("families") if isinstance(packet["task"], dict) else None
    if not isinstance(families, dict) or not set(families) <= set(FAMILIES) or packet["task"] != task_for(families):
        raise ContractError("task definition differs from the published contract")
    _keys(packet["limits"], WORK_KINDS, "limits")
    for kind in WORK_KINDS:
        _int(packet["limits"][kind], f"limits.{kind}", 0)

    seen = set()
    arity = {}
    for law in _list(packet["laws"], "laws"):
        _keys(law, ("id", "arity"), "law")
        _new_id(law["id"], "L", seen)
        if type(law["arity"]) is not int or not families_for(law["arity"], families):
            raise ContractError(f"{law['id']}: unsupported arity")
        arity[law["id"]] = law["arity"]
    if not arity:
        raise ContractError("packet has no laws")

    per_law = dict.fromkeys(arity, 0)
    values = {}
    for rec in _list(packet["records"], "records"):
        _keys(rec, ("id", "law", "inputs", "value", "tolerance"), "record")
        _new_id(rec["id"], "R", seen)
        if not isinstance(rec["law"], str) or rec["law"] not in arity:
            raise ContractError(f"{rec['id']}: unknown law")
        ranges = DOMAINS[arity[rec["law"]]]
        if len(_list(rec["inputs"], "inputs")) != len(ranges):
            raise ContractError(f"{rec['id']}: wrong number of inputs")
        for value, (lo, hi) in zip(rec["inputs"], ranges):
            _int(value, f"{rec['id']}.inputs", lo, hi)
        _int(rec["value"], f"{rec['id']}.value")
        _int(rec["tolerance"], f"{rec['id']}.tolerance", 0)
        per_law[rec["law"]] += 1
        values[rec["id"]] = rec["value"]
    for law_id, count in per_law.items():
        if count <= MAX_FAULTS:
            raise ContractError(f"{law_id}: needs more than {MAX_FAULTS} records")

    claims = {}
    for claim in _list(packet["claims"], "claims"):
        _keys(claim, ("id", "op", "derived_from", "mentions", "value"), "claim")
        _new_id(claim["id"], "C", seen)
        claims[claim["id"]] = claim
    for cid, claim in claims.items():
        if claim["op"] not in OPS:
            raise ContractError(f"{cid}: unknown op")
        parents = _list(claim["derived_from"], "derived_from")
        reading = claim["op"] == "reading"
        pool = values if reading else claims
        for ref in parents:
            if not isinstance(ref, str) or ref not in pool:
                raise ContractError(f"{cid}: bad derived_from reference {ref!r}")
        size_ok = len(parents) == 1 if reading else len(parents) >= 2
        if claim["op"] == "difference":
            size_ok = len(parents) == 2
        if not size_ok or len(set(parents)) != len(parents):
            raise ContractError(f"{cid}: wrong derived_from list")
        for ref in _list(claim["mentions"], "mentions"):
            if not isinstance(ref, str) or ref not in claims or ref == cid:
                raise ContractError(f"{cid}: bad mention {ref!r}")
        _int(claim["value"], f"{cid}.value")

    # Peel claims whose parents are resolved; anything left over is on a cycle.
    pending = dict(claims)
    while pending:
        ready = [c for c, claim in pending.items() if all(p in values for p in claim["derived_from"])]
        if not ready:
            raise ContractError("derived_from links contain a cycle")
        for cid in ready:
            claim = pending.pop(cid)
            values[cid] = apply_op(claim["op"], [values[p] for p in claim["derived_from"]])
            if values[cid] != claim["value"]:
                raise ContractError(f"{cid}: value does not follow from its parents")

    queries = _list(packet["queries"], "queries")
    if any(not isinstance(q, str) or q not in claims for q in queries) or len(set(queries)) != len(queries):
        raise ContractError("queries must be distinct claim ids")
    return packet
