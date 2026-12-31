"""Deterministic scorer. Compares answers with what the evidence supports.

The reference is the exhaustive oracle's reading of the public packet, not the hidden
rule alone: a system is never rewarded for guessing something the evidence cannot show,
and never punished for giving a different but equivalent rule.
"""

import re

from ..contract.answer import validate_answer
from ..contract.codec import ContractError, dumps, loads, sha256
from ..contract.families import signature
from ..contract.packet import MAX_FAULTS, WORK_KINDS
from ..oracle.version_space import claim_roots, disagreements
from ..private.config import PROFILES, make_config
from ..private.truth import IntegrityError, check_truth, refusing
from .regenerate import check_regeneration

MODES = ("development", "confirmatory")
COMMITMENT_REF = re.compile(r"[ -~]{1,200}\Z")  # printable ASCII, so the scores stay canonical


def ratio(num, den):
    """Fraction with an explicit null when there is nothing to measure."""
    return {"num": num, "den": den, "value": round(num / den, 6) if den else None}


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


def _score_detours(packet, reference, answer):
    """Diagnostic only: does a chain avoid steps that also rest on a false record?

    Every valid chain earns full marks, because the task asks for nothing more, and no
    system is told about this measure. It covers the claim-source pairs with a choice: at
    least one path whose intermediate claims rest on no other certain contradiction, and
    at least one path where some do. any_path is the share of clean paths, which is what
    picking a path at random would achieve on average.
    """
    parents = {c["id"]: c["derived_from"] for c in packet["claims"]}
    roots = claim_roots(packet)
    false = {rid for rid, tag in reference["records"].items() if tag == "contradictory"}
    pairs = given = clean_given = hops = 0
    by_chance = 0.0
    for cid, ref in reference["claims"].items():
        sources = answer["claims"][cid]["sources"]
        for rid in ref["sources"]:
            memo = {}

            def paths(node):
                """(all paths, clean paths) from node down to rid."""
                if node == rid:
                    return 1, 1
                if node not in parents or rid not in roots[node]:
                    return 0, 0
                if node not in memo:
                    below = [paths(p) for p in parents[node]]
                    clean = node == cid or not (roots[node] & false) - {rid}
                    memo[node] = sum(b[0] for b in below), sum(b[1] for b in below) if clean else 0
                return memo[node]

            total, clean = paths(cid)
            if not 0 < clean < total:
                continue
            pairs += 1
            by_chance += clean / total
            if rid in sources and _chain_ok(sources[rid], cid, rid, parents):
                given += 1
                hops += len(sources[rid]) - 1
                clean_given += all(not (roots[step] & false) - {rid} for step in sources[rid][1:-1])
    return {
        "pairs_with_a_choice": pairs,
        "clean_chains": ratio(clean_given, given),
        "any_path": round(by_chance / pairs, 6) if pairs else None,
        "hops": ratio(hops, given),
    }


def empty_answer(packet):
    """What a system that produced nothing usable is scored as."""
    return {
        "schema": "genesis.answer/2",
        "laws": {law["id"]: {"status": "unresolved"} for law in packet["laws"]},
        "records": {r["id"]: "unresolved" for r in packet["records"]},
        "claims": {cid: {"status": "unresolved", "sources": {}} for cid in packet["queries"]},
        "work": dict.fromkeys(WORK_KINDS, 0),
    }


def _is_silent(answer):
    return (
        all(entry["status"] == "unresolved" for entry in answer["laws"].values())
        and all(tag == "unresolved" for tag in answer["records"].values())
        and all(c["status"] == "unresolved" and not c["sources"] for c in answer["claims"].values())
    )


def score(packet, truth, answer_bytes, stderr=b"", outcome="ok"):
    """Score one raw answer.

    execution.status keeps two things apart that earn the same marks: `abstained` is a
    valid answer that leaves everything unresolved, `invalid` is an execution that broke
    the rules or failed. An invalid answer is scored as if nothing had been said.
    """
    answer, reason, problem = None, None, None
    secrets = [truth["canary"].encode(), truth["seed"].encode()]
    if any(s in answer_bytes or s in stderr for s in secrets):
        reason, problem = "leak", "LEAK: output contains private truth material"
    elif outcome != "ok":
        reason, problem = outcome, f"the investigator did not finish: {outcome}"
    else:
        try:
            answer = validate_answer(packet, loads(answer_bytes))
        except ContractError as exc:
            reason, problem = "malformed", f"invalid answer: {exc}"
        else:
            over = [kind for kind in WORK_KINDS if answer["work"][kind] > packet["limits"][kind]]
            if over:
                reason, problem = "over_budget", f"reports more work than allowed: {', '.join(over)}"
    reported = answer["work"] if answer else None
    if problem:
        answer = empty_answer(packet)
    reference = truth["reference"]
    return {
        "valid": problem is None,
        "problem": problem,
        "execution": {
            "status": "invalid" if problem else "abstained" if _is_silent(answer) else "answered",
            "reason": reason,
        },
        "conflict_detection": _score_conflicts(reference, truth["hidden_records"], answer),
        "traceability": _score_traces(packet, reference, answer),
        "chain_diagnostic": _score_detours(packet, reference, answer),
        "rule_recovery": _score_rules(packet, reference, answer),
        "work_self_reported": reported,
    }


def _profile_of(config):
    """The published profile with exactly these settings, if there is one."""
    return next((name for name in PROFILES if make_config(name) == config), "custom")


def score_all(packet_bytes, truth_bytes, answers, commitment=None, mode="development", commitment_ref=None):
    """answers: system name -> (stdout, stderr, outcome). Pure and order-independent.

    Which systems must be present is checked where a run is accepted, in manifest.py.

    mode "confirmatory" is refused without a commitment and a note of where it was kept,
    and for public development seeds, whose truth anyone can rebuild. The note is recorded
    as given. No program can check that a hash really was put out of reach beforehand:
    that is for whoever reads the scores to establish from the place the note names.
    """
    if mode not in MODES:
        raise IntegrityError(f"unknown mode {mode!r}")
    noted = isinstance(commitment_ref, str) and COMMITMENT_REF.match(commitment_ref) is not None
    if mode == "confirmatory" and commitment is None:
        raise IntegrityError("confirmatory mode needs the hash of the truth file, stored elsewhere before the run")
    if mode == "confirmatory" and not noted:
        raise IntegrityError("confirmatory mode needs a note of where that hash was kept: 1 to 200 printable characters")
    if commitment_ref is not None and (commitment is None or not noted):
        raise IntegrityError("a note of where the hash was kept needs the hash, and 1 to 200 printable characters")
    packet, truth = check_truth(packet_bytes, truth_bytes, commitment)
    if mode == "confirmatory" and truth["seed"].startswith("dev:"):
        raise IntegrityError("confirmatory mode refuses a public development seed: anyone can rebuild its truth")
    check_regeneration(packet_bytes, truth_bytes, truth)
    with refusing():
        config = truth["config"]
        return {
            "schema": "genesis.scores/3",
            "mode": mode,
            "packet_sha256": sha256(packet_bytes),
            "truth_sha256": sha256(truth_bytes),
            "truth_commitment": "matched" if commitment is not None else "not supplied",
            "commitment_ref": commitment_ref,
            "truth_regeneration": "matched",
            "config": {"profile": _profile_of(config), "sha256": sha256(dumps(config)), "settings": config},
            "allowances": packet["limits"],
            "systems": {name: score(packet, truth, *answers[name]) for name in sorted(answers)},
        }


__all__ = ["IntegrityError", "MODES", "check_truth", "empty_answer", "ratio", "score", "score_all"]
