"""Answer format shared by all four systems, with strict validation."""

from .codec import ContractError
from .families import FAMILIES, is_valid
from .packet import _keys

ANSWER_SCHEMA = "genesis.answer/1"
RECORD_LABELS = ("consistent", "contradictory", "undetermined", "unresolved")
CLAIM_LABELS = ("sound", "tainted", "indeterminate", "unresolved")


def _rule(rule, arity, where):
    _keys(rule, ("family", "params"), where)
    family, params = rule["family"], rule["params"]
    if not isinstance(family, str) or not isinstance(params, list) or not is_valid(family, params):
        raise ContractError(f"{where}: not a member of a published family")
    if FAMILIES[family][0] != arity:
        raise ContractError(f"{where}: family has the wrong arity")


def _coverage(section, expected, where):
    if not isinstance(section, dict) or set(section) != set(expected):
        raise ContractError(f"{where}: must cover exactly the ids in the packet")


def validate_answer(packet, answer):
    """Raise ContractError unless answer is well formed for packet.

    Checks form only. Whether a rule, label or chain is right is the scorer's job.
    """
    _keys(answer, ("schema", "laws", "records", "claims", "work_units"), "answer")
    if answer["schema"] != ANSWER_SCHEMA:
        raise ContractError("unsupported answer schema")
    if type(answer["work_units"]) is not int or answer["work_units"] < 0:
        raise ContractError("work_units must be a non-negative integer")

    arity = {law["id"]: law["arity"] for law in packet["laws"]}
    _coverage(answer["laws"], arity, "laws")
    for law_id, entry in answer["laws"].items():
        status = entry.get("status") if isinstance(entry, dict) else None
        if status == "determined":
            _keys(entry, ("status", "rule"), law_id)
            _rule(entry["rule"], arity[law_id], law_id)
        elif status == "underdetermined":
            _keys(entry, ("status", "witnesses"), law_id)
            if not isinstance(entry["witnesses"], list) or len(entry["witnesses"]) != 2:
                raise ContractError(f"{law_id}: exactly two witnesses are required")
            for rule in entry["witnesses"]:
                _rule(rule, arity[law_id], law_id)
        elif status == "unresolved":
            _keys(entry, ("status",), law_id)
        else:
            raise ContractError(f"{law_id}: unknown law status")

    _coverage(answer["records"], [r["id"] for r in packet["records"]], "records")
    for rec_id, label in answer["records"].items():
        if label not in RECORD_LABELS:
            raise ContractError(f"{rec_id}: unknown record label")

    _coverage(answer["claims"], packet["queries"], "claims")
    for cid, entry in answer["claims"].items():
        _keys(entry, ("status", "sources"), cid)
        if entry["status"] not in CLAIM_LABELS:
            raise ContractError(f"{cid}: unknown claim status")
        if not isinstance(entry["sources"], dict):
            raise ContractError(f"{cid}: sources must map record id to chain")
        for chain in entry["sources"].values():
            if not isinstance(chain, list) or not all(isinstance(step, str) for step in chain):
                raise ContractError(f"{cid}: a chain must be a list of ids")
    return answer
