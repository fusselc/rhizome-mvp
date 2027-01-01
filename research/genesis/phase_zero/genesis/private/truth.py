"""The private truth artifact: its format, and every check it must pass before use.

These checks show that a truth file is complete, consistent with its packet, and that its
settings could have produced that packet. They cannot show that it is the original: for an
underdetermined law, someone could write in a different rule that fits and adjust the
offsets to match. The evaluator therefore also rebuilds the world from its seed
(evaluator/regenerate.py), and a hash stored somewhere else beforehand settles the rest,
which is what the commitment is for.
"""

import contextlib
import re

from ..contract.codec import ContractError, dumps, loads, sha256
from ..contract.families import FAMILIES, is_valid, predict
from ..contract.packet import MAX_FAULTS, _int, _keys, full_limits, validate_packet
from ..oracle.version_space import analyse
from .config import LAWS, MAX_DESIGNS, validate_config

TRUTH_SCHEMA = "genesis.truth/2"
FAULT_GAP = (4, 11)  # distance of an injected contradiction from the true value
SEED = re.compile(r"dev:\d{1,9}\Z|private:[0-9a-f]{64}\Z")


class IntegrityError(RuntimeError):
    """The files are incomplete, inconsistent or not the ones that were committed to."""


@contextlib.contextmanager
def refusing():
    """Whatever goes wrong inside is a refusal, so that nothing is ever scored by accident.

    A failure the checks foresee keeps its own message: a breach of a published format, or
    a file that cannot be read or written. Any other is a defect in this code, and is
    reported as unexpected with its type. It is a refusal all the same.
    """
    try:
        yield
    except IntegrityError:
        raise
    except (ContractError, OSError) as exc:
        raise IntegrityError(str(exc)) from exc
    except Exception as exc:
        raise IntegrityError(f"unexpected {type(exc).__name__}: {exc}") from exc


def limits_for(packet, config):
    full = full_limits(packet)
    return {kind: full[kind] * config[f"{kind}_percent"] // 100 for kind in full}


def _check_format(packet, truth):
    _keys(truth, ("schema", "seed", "config", "canary", "packet_sha256", "hidden_laws", "hidden_records", "reference"), "truth")
    if truth["schema"] != TRUTH_SCHEMA:
        raise IntegrityError("unsupported truth schema")
    if not isinstance(truth["seed"], str) or not SEED.match(truth["seed"]):
        raise IntegrityError("malformed seed")
    if not isinstance(truth["canary"], str) or not re.fullmatch(r"[0-9a-f]{32}", truth["canary"]):
        raise IntegrityError("malformed canary")
    validate_config(truth["config"])
    if truth["config"]["families"] != sorted(packet["task"]["families"]):
        raise IntegrityError("the packet's rule families differ from the configured ones")
    if packet["limits"] != limits_for(packet, truth["config"]):
        raise IntegrityError("the packet's allowance differs from the configured one")
    # Full coverage: every public law and record, and nothing else.
    _keys(truth["hidden_laws"], [law["id"] for law in packet["laws"]], "hidden_laws")
    _keys(truth["hidden_records"], [r["id"] for r in packet["records"]], "hidden_records")
    for law_id, hidden in truth["hidden_laws"].items():
        _keys(hidden, ("rule", "faults", "designs"), law_id)
        _keys(hidden["rule"], ("family", "params"), law_id)
        _int(hidden["faults"], f"{law_id}.faults", 0, MAX_FAULTS)
        _int(hidden["designs"], f"{law_id}.designs", 1, MAX_DESIGNS)
    for rid, hidden in truth["hidden_records"].items():
        _keys(hidden, ("injected", "offset"), rid)
        _int(hidden["offset"], f"{rid}.offset")
        if type(hidden["injected"]) is not bool:
            raise IntegrityError(f"{rid}: injected must be true or false")


def _check_content(packet, truth):
    """Every published value must follow from its hidden rule and hidden offset."""
    arity = {law["id"]: law["arity"] for law in packet["laws"]}
    for law_id, hidden in truth["hidden_laws"].items():
        family, params = hidden["rule"]["family"], hidden["rule"]["params"]
        if not isinstance(family, str) or not isinstance(params, list) or not is_valid(family, params):
            raise IntegrityError(f"{law_id}: the hidden rule is not a published rule")
        if FAMILIES[family][0] != arity[law_id] or family not in truth["config"]["families"]:
            raise IntegrityError(f"{law_id}: the hidden rule is not available for this law")
    faults = dict.fromkeys(arity, 0)
    for r in packet["records"]:
        rule, hidden = truth["hidden_laws"][r["law"]]["rule"], truth["hidden_records"][r["id"]]
        offset = hidden["offset"]
        if r["value"] != predict(rule["family"], rule["params"], r["inputs"]) + offset:
            raise IntegrityError(f"{r['id']}: value is not the hidden rule plus the hidden offset")
        if hidden["injected"]:
            faults[r["law"]] += 1
            if not FAULT_GAP[0] <= abs(offset) <= FAULT_GAP[1] or abs(offset) <= r["tolerance"]:
                raise IntegrityError(f"{r['id']}: injected fault has an impossible size")
        elif abs(offset) > r["tolerance"]:
            raise IntegrityError(f"{r['id']}: noise exceeds the stated tolerance")
    for law_id, hidden in truth["hidden_laws"].items():
        if faults[law_id] != hidden["faults"]:
            raise IntegrityError(f"{law_id}: number of injected faults differs from the one recorded")


def _check_settings(packet, truth, reference):
    """Could the generator have made this packet from these settings?

    Only what a setting makes certain is checked. A chance strictly between 0 and 100
    percent allows every mix of outcomes, so no observed share is held against it: doing
    that would refuse honest worlds. Settings that fit the packet but were not the ones
    used are caught when the world is rebuilt from its seed, not here.
    """
    config = truth["config"]

    def require(ok, problem):
        if not ok:
            raise IntegrityError(f"the settings cannot have produced this world: {problem}")

    require(len(packet["laws"]) == LAWS, f"{len(packet['laws'])} laws, not {LAWS}")
    rows = {law["id"]: [] for law in packet["laws"]}
    for r in packet["records"]:
        rows[r["law"]].append(r)
    (few, many), (narrow, wide) = config["records"], config["inputs"]
    for law_id, mine in rows.items():
        require(few <= len(mine) <= many, f"{law_id} has {len(mine)} records")
        distinct = len({tuple(r["inputs"]) for r in mine})
        # A law with fewer records than the lower bound on inputs uses each record once.
        require(min(narrow, len(mine)) <= distinct <= wide, f"{law_id} has {distinct} distinct inputs")

    tolerances = {r["tolerance"] for r in packet["records"]}
    require(tolerances <= {0, 1}, "a tolerance other than 0 or 1")
    require(config["noisy_percent"] > 0 or tolerances == {0}, "noisy records, with noise switched off")
    require(config["noisy_percent"] < 100 or tolerances == {1}, "exact records, with every record noisy")
    faults = {hidden["faults"] for hidden in truth["hidden_laws"].values()}
    require(config["fault_percent"][1] > 0 or faults == {0}, "faults, with faults switched off")
    require(config["fault_percent"][0] < 100 or faults == {MAX_FAULTS}, "a law without both faults, which were certain")
    statuses = {law["status"] for law in reference["laws"].values()}
    require(config["open_percent"][1] > 0 or statuses == {"determined"}, "an open law, with none allowed")
    require(config["open_percent"][0] < 100 or statuses == {"underdetermined"}, "a determined law, with none allowed")

    # Evidence: half of the records are read, once each, and every layer rests on the one below.
    readings = [c["derived_from"][0] for c in packet["claims"] if c["op"] == "reading"]
    require(len(readings) == len(packet["records"]) // 2, f"{len(readings)} readings")
    require(len(set(readings)) == len(readings), "a record that is read twice")
    parents = {c["id"]: c["derived_from"] for c in packet["claims"] if c["op"] != "reading"}
    depth = {c["id"]: 0 for c in packet["claims"] if c["op"] == "reading"}
    while len(depth) < len(packet["claims"]):
        ready = {cid: refs for cid, refs in parents.items() if cid not in depth and all(p in depth for p in refs)}
        require(ready, "claims that rest on themselves")
        depth.update({cid: 1 + max(depth[p] for p in refs) for cid, refs in ready.items()})
    sizes = [sum(depth[cid] == layer for cid in parents) for layer in range(1, max(depth.values()) + 1)]
    require(sizes == config["layers"], f"claim layers of {sizes}")
    low, high = config["fan_in"]
    for cid, refs in parents.items():
        # A difference always has two parents, and is only on offer when two are allowed.
        require(low <= len(refs) <= high, f"{cid} has {len(refs)} parents")
    require(packet["queries"] == sorted(parents), "queries other than every derived claim")


def check_truth(packet_bytes, truth_bytes, commitment=None):
    """Return (packet, truth), or raise IntegrityError. No other exception leaves here.

    commitment: SHA-256 of the original truth file, kept somewhere the file's holder
    could not change. Without it, only consistency is checked.
    """
    with refusing():
        if commitment is not None and sha256(truth_bytes) != commitment:
            raise IntegrityError("the truth file is not the one that was committed to")
        packet, truth = validate_packet(loads(packet_bytes)), loads(truth_bytes)
        if dumps(packet) != packet_bytes or dumps(truth) != truth_bytes:
            raise IntegrityError("packet and truth must be in canonical form")
        _check_format(packet, truth)
        if truth["packet_sha256"] != sha256(packet_bytes):
            raise IntegrityError("the truth file belongs to a different packet")
        _check_content(packet, truth)
        # The hidden rule fits within the fault bound, as just checked, so the oracle finds a rule.
        reference = analyse(packet)
        if reference != truth["reference"]:
            raise IntegrityError("the recomputed reference differs from the truth file")
        certain = {rid for rid, tag in reference["records"].items() if tag == "contradictory"}
        if not all(truth["hidden_records"][rid]["injected"] for rid in certain):
            raise IntegrityError("the oracle calls an honest record contradictory")
        _check_settings(packet, truth, reference)
    return packet, truth
