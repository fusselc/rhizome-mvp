"""Evaluator-side public development study. Workers receive only packet bytes and a policy."""

import argparse
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from genesis.contract.codec import dumps, loads, sha256
from genesis.contract.packet import validate_packet
from genesis.evaluator.score import IntegrityError, check_truth, empty_answer, score
from genesis.generator.world import generate
from genesis.private.config import make_config


SEEDS = tuple(range(31, 41))
STOCK = ("baseline", "inference-1", "traversal-2", "nothing")
STRESS = ("baseline", "faults-none", "faults-max", "chains-deep")
CELLS = tuple(f"{i:03b}" for i in range(8))
MATCHED = CELLS + ("prefix", "greedy", "greedy_b")
CONTEXT = ("table_conflict", "symbolic")
MEASURED = ("cpu_ns", "rss_kib", "setup_ns", "preprocess_ns", "solve_ns")


def world(seed, profile="baseline"):
    """Validate the unmodified packet and development reference before applying any cap."""
    if type(seed) is not int or not 0 <= seed < 10**9:
        raise ValueError("expected a public development seed number")
    packet, truth = generate(f"dev:{seed}", make_config(profile))
    return check_truth(dumps(packet), dumps(truth))


def cases(seed):
    # Generate the baseline once. Only the public inference allowance is changed
    # on stress copies. They are scored individually, outside the Genesis manifest.
    for profile in dict.fromkeys(STOCK + STRESS):
        packet, truth = world(seed, profile)
        if profile in STOCK:
            yield profile, 0, packet, truth
        if profile in STRESS:
            for cap in (25, 50, 75):
                limits = dict(packet["limits"], inference=len(packet["records"]) * cap // 100)
                yield profile, cap, validate_packet(dict(packet, limits=limits)), truth


def _query_counts(packet, reference, answer):
    """Score the conjunction per query, independently checking every reported edge."""
    edges = {(c["id"], parent) for c in packet["claims"] for parent in c["derived_from"]}
    exact = resolved = unresolved = 0
    for cid, expected in reference["claims"].items():
        claim = answer["claims"][cid]
        sources = claim["sources"]
        traced = set(sources) == set(expected["sources"]) and all(
            len(path) >= 2 and path[0] == cid and path[-1] == rid
            and all(edge in edges for edge in zip(path, path[1:]))
            for rid, path in sources.items()
        )
        exact += traced
        resolved += traced and claim["status"] == expected["status"]
        unresolved += claim["status"] == "unresolved"
    return resolved, exact, unresolved


def evaluate(packet, truth, stdout, stderr=b"", outcome="ok"):
    """Original individual scorer plus exact-and-correct coverage and error counts."""
    result = score(packet, truth, stdout, stderr, outcome)
    valid = result["valid"]
    answer = loads(stdout) if valid else empty_answer(packet)
    q, exact, abstain = _query_counts(packet, truth["reference"], answer)
    if exact != result["traceability"]["exact"]["num"]:
        raise IntegrityError("trace checks disagree with Genesis")
    rules = result["rule_recovery"]
    conflicts = result["conflict_detection"]
    unclassified = sum(v == "unresolved" for v in rules["verdicts"].values())
    n = len(packet["queries"])
    nlaws, laws = rules["accuracy"]["den"], rules["accuracy"]["num"]
    nrecords, records = conflicts["label_accuracy"]["den"], conflicts["label_accuracy"]["num"]
    # Invalid answers receive no credit and are distinct from voluntary abstentions.
    bad_queries = n - q - abstain
    bad_laws = nlaws - laws - unclassified
    bad_records = nrecords - records - conflicts["unresolved"]
    work = result["work_self_reported"] or {}
    return dict(
        q=q, n=n, exact=exact, unresolved=abstain if valid else 0,
        laws=laws, nlaws=nlaws, unresolved_laws=unclassified if valid else 0,
        determined=rules["determined_recovered"]["num"],
        ndetermined=rules["determined_recovered"]["den"],
        records=records, nrecords=nrecords, unresolved_records=conflicts["unresolved"] if valid else 0,
        tp=conflicts["precision"]["num"], flagged=conflicts["precision"]["den"],
        positives=conflicts["recall"]["den"],
        wrong_queries=bad_queries, wrong_laws=bad_laws, wrong_records=bad_records,
        wrong=bad_queries + bad_laws + bad_records,
        invalid=int(not valid), execution=result["execution"]["status"], reason=result["execution"]["reason"],
        inference=work.get("inference"), traversal=work.get("traversal"),
        limit_inference=packet["limits"]["inference"], limit_traversal=packet["limits"]["traversal"],
        answer_hash=sha256(stdout), packet_hash=sha256(dumps(packet)),
    )


def _invoke(packet_bytes, policy):
    # Dedicated interpreter per call, including replays. No sandbox enforcement.
    env = {"PYTHONHASHSEED": "0", "PYTHONPATH": "research/genesis/phase_zero:research/phase_one"}
    start = time.perf_counter_ns()
    try:
        proc = subprocess.run(
            [sys.executable, "-B", "-m", "synthesis.worker", policy], input=packet_bytes,
            capture_output=True, env=env, timeout=120,
        )
        outcome = "ok" if proc.returncode == 0 else "crash"
        stdout, stderr = proc.stdout, proc.stderr
    except subprocess.TimeoutExpired as exc:
        outcome, stdout, stderr = "timeout", exc.stdout or b"", exc.stderr or b""
    return stdout, stderr, outcome, time.perf_counter_ns() - start


def _run(packet, truth, policy, replay):
    data = dumps(packet)
    stdout, stderr, outcome, wall = _invoke(data, policy)
    row = evaluate(packet, truth, stdout, stderr, outcome)
    row["replayed"] = False
    if row["invalid"]:
        return dict(row, predictions=None), dict(dict.fromkeys(MEASURED), wall_ns=wall)
    stats = loads(stderr)
    if not isinstance(stats, dict) or any(
        type(stats.get(key)) is not int or stats[key] < 0 for key in MEASURED + ("predictions",)
    ):
        raise IntegrityError(f"missing or invalid diagnostics for {policy}")
    row["predictions"] = stats["predictions"]
    if replay:
        repeated, diagnostics, status, _ = _invoke(data, policy)
        again = evaluate(packet, truth, repeated, diagnostics, status)
        if again["invalid"] or repeated != stdout or loads(diagnostics)["predictions"] != row["predictions"]:
            raise IntegrityError(f"replay failed for {policy} on {row['packet_hash']}")
        row["replayed"] = True
    return row, {"wall_ns": wall, **{k: stats[k] for k in MEASURED}}


def run(out, seeds=SEEDS):
    if not seeds or len(set(seeds)) != len(seeds):
        raise ValueError("specify distinct public development seeds")
    out.mkdir(parents=True, exist_ok=False)
    with (
        (out / "records.jsonl").open("xb") as records,
        (out / "measurements.jsonl").open("xb") as measurements,
        ThreadPoolExecutor(max_workers=2) as pool,
    ):
        for i, seed in enumerate(seeds):
            for j, (profile, cap, packet, truth) in enumerate(cases(seed)):
                policies = MATCHED if cap else MATCHED + CONTEXT
                rotate = (i + j) % len(policies)
                replay = i == 0 and profile == "baseline" and cap in (0, 50)
                jobs = {
                    p: pool.submit(_run, packet, truth, p, replay)
                    for p in policies[rotate:] + policies[:rotate]
                }
                # Persist in fixed order regardless of scheduling. Preserve prior rows on failure.
                for policy in policies:
                    key = dict(seed=seed, profile=profile, cap=cap, policy=policy)
                    row, timing = jobs[policy].result()
                    records.write(dumps(key | row))
                    measurements.write(dumps(key | timing))
                    if row["invalid"]:
                        for job in jobs.values():
                            job.cancel()
                        raise IntegrityError(f"invalid answer {key} ({row['reason']})")
                records.flush()
                measurements.flush()
            print(f"Completed development seed {seed}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path, help="new output directory")
    parser.add_argument("--seeds", type=int, nargs="+", default=SEEDS,
                        help="public development numbers for debugging only")
    args = parser.parse_args()
    run(args.out, args.seeds)
