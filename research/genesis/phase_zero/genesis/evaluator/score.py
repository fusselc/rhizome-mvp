"""Deterministic scorer. Compares answers with what the evidence supports.

The reference is the exhaustive oracle's reading of the public packet, not the hidden
rule alone: a system is never rewarded for guessing something the evidence cannot show,
and never punished for giving a different but equivalent rule.
"""

from ..contract.answer import validate_answer
from ..contract.codec import ContractError, dumps, loads, sha256
from ..contract.families import signature
from ..contract.packet import MAX_FAULTS, validate_packet
from ..oracle.version_space import analyse, disagreements


class IntegrityError(RuntimeError):
    """Packet and truth do not belong together, or the oracle contradicts the generator."""


def ratio(num, den):
    """Fraction with an explicit null when there is nothing to measure."""
    return {"num": num, "den": den, "value": round(num / den, 6) if den else None}


def check_truth(packet_bytes, truth):
    """Re-derive everything derivable before trusting the truth artifact."""
    packet = validate_packet(loads(packet_bytes))
    if truth.get("schema") != "genesis.truth/1" or truth["packet_sha256"] != sha256(packet_bytes):
        raise IntegrityError("truth artifact does not match this packet")
    if analyse(packet) != truth["reference"]:
        raise IntegrityError("recomputed oracle differs from the truth artifact")
    by_law = {law["id"]: [] for law in packet["laws"]}
    for r in packet["records"]:
        by_law[r["law"]].append(r)
    injected = {rid for rid, t in truth["hidden_records"].items() if t["injected"]}
    for law_id, hidden in truth["hidden_laws"].items():
        rule = hidden["rule"]
        misses = disagreements(rule["family"], rule["params"], by_law[law_id])
        if misses != injected & {r["id"] for r in by_law[law_id]} or len(misses) > MAX_FAULTS:
            raise IntegrityError(f"{law_id}: injected faults do not match the hidden rule")
    certain = {rid for rid, tag in truth["reference"]["records"].items() if tag == "contradictory"}
    if not certain <= injected:
        raise IntegrityError("oracle calls an honest record contradictory")
    return packet


def _same_rule(rule, other):
    return signature(rule["family"], rule["params"]) == signature(other["family"], other["params"])


def _score_rules(packet, reference, answer):
    by_law = {law["id"]: [] for law in packet["laws"]}
    for r in packet["records"]:
        by_law[r["law"]].append(r)
    verdicts = {}
    for law_id, ref in reference["laws"].items():
        given = answer["laws"][law_id]
        if given["status"] == "unresolved":
            verdict = "unresolved"
        elif ref["status"] == "determined":
            if given["status"] == "underdetermined":
                verdict = "overcautious"
            else:
                verdict = "correct" if _same_rule(given["rule"], ref["rule"]) else "wrong_rule"
        elif given["status"] == "determined":
            verdict = "overclaimed"
        else:
            first, second = given["witnesses"]
            admissible = all(
                len(disagreements(w["family"], w["params"], by_law[law_id])) <= MAX_FAULTS for w in (first, second)
            )
            verdict = "correct" if admissible and not _same_rule(first, second) else "bad_witnesses"
        verdicts[law_id] = verdict
    of_kind = {
        kind: [law_id for law_id, ref in reference["laws"].items() if ref["status"] == kind]
        for kind in ("determined", "underdetermined")
    }
    right = {law_id for law_id, v in verdicts.items() if v == "correct"}
    return {
        "accuracy": ratio(len(right), len(verdicts)),
        "determined_recovered": ratio(len(right & set(of_kind["determined"])), len(of_kind["determined"])),
        "underdetermined_shown": ratio(len(right & set(of_kind["underdetermined"])), len(of_kind["underdetermined"])),
        "verdicts": verdicts,
    }


def _score_conflicts(reference, hidden, answer):
    expected, given = reference["records"], answer["records"]
    flagged = {r for r, tag in given.items() if tag == "contradictory"}
    real = {r for r, tag in expected.items() if tag == "contradictory"}
    hits = len(flagged & real)
    noisy = {r for r, t in hidden.items() if not t["injected"] and t["offset"] != 0}
    unclear = {r for r, tag in expected.items() if tag == "undetermined"}
    return {
        "precision": ratio(hits, len(flagged)),
        "recall": ratio(hits, len(real)),
        "f1": ratio(2 * hits, len(flagged) + len(real)),
        "label_accuracy": ratio(sum(given[r] == tag for r, tag in expected.items()), len(expected)),
        "noise_called_contradiction": ratio(len(flagged & noisy), len(noisy)),
        "undetermined_recognised": ratio(sum(given[r] == "undetermined" for r in unclear), len(unclear)),
        "unresolved": sum(tag == "unresolved" for tag in given.values()),
    }


def _chain_ok(chain, claim_id, record_id, parents):
    return (
        len(chain) >= 2
        and chain[0] == claim_id
        and chain[-1] == record_id
        and all(b in parents.get(a, ()) for a, b in zip(chain, chain[1:]))
    )


def _score_traces(packet, reference, answer):
    parents = {c["id"]: c["derived_from"] for c in packet["claims"]}
    exact = hits = named = real = good_chains = status = 0
    for cid, ref in reference["claims"].items():
        sources, expected = answer["claims"][cid]["sources"], set(ref["sources"])
        chains_ok = [_chain_ok(chain, cid, rid, parents) for rid, chain in sources.items()]
        exact += set(sources) == expected and all(chains_ok)
        hits += len(expected & set(sources))
        named += len(sources)
        real += len(expected)
        good_chains += sum(chains_ok)
        status += answer["claims"][cid]["status"] == ref["status"]
    total = len(reference["claims"])
    return {
        "exact": ratio(exact, total),
        "source_precision": ratio(hits, named),
        "source_recall": ratio(hits, real),
        "valid_chains": ratio(good_chains, named),
        "claim_status_accuracy": ratio(status, total),
    }


def empty_answer(packet):
    """What a system that produced nothing usable is scored as."""
    return {
        "schema": "genesis.answer/1",
        "laws": {law["id"]: {"status": "unresolved"} for law in packet["laws"]},
        "records": {r["id"]: "unresolved" for r in packet["records"]},
        "claims": {cid: {"status": "unresolved", "sources": {}} for cid in packet["queries"]},
        "work_units": 0,
    }


def score(packet, truth, answer_bytes, stderr=b""):
    """Score one raw answer. Malformed or leaking answers score as if nothing was answered."""
    problem = None
    secrets = [truth["canary"].encode(), truth["seed"].encode()]
    if any(s in answer_bytes or s in stderr for s in secrets):
        problem = "LEAK: output contains private truth material"
    try:
        answer = validate_answer(packet, loads(answer_bytes))
    except ContractError as exc:
        problem = problem or f"invalid answer: {exc}"
    if problem:
        answer = empty_answer(packet)
    reference = truth["reference"]
    return {
        "valid": problem is None,
        "problem": problem,
        "conflict_detection": _score_conflicts(reference, truth["hidden_records"], answer),
        "traceability": _score_traces(packet, reference, answer),
        "rule_recovery": _score_rules(packet, reference, answer),
        "work_units_self_reported": answer["work_units"],
    }


def score_all(packet_bytes, truth, answers):
    """answers: system name -> (stdout bytes, stderr bytes). Pure and order-independent."""
    packet = check_truth(packet_bytes, truth)
    return {
        "schema": "genesis.scores/1",
        "packet_sha256": sha256(packet_bytes),
        "truth_sha256": sha256(dumps(truth)),
        "systems": {name: score(packet, truth, *answers[name]) for name in sorted(answers)},
    }
