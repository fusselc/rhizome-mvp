"""Evaluator for deterministic public evidence revisions, separate from Genesis scoring."""

import argparse
from pathlib import Path
import subprocess
import sys

from genesis.contract.codec import dumps, loads, sha256

from .stream import assess, events, reference
from .study import CELLS, SEEDS, world


def replay(packet, trials, policy):
    data = dumps(packet) + b"".join(map(dumps, trials))
    result = subprocess.run(
        [sys.executable, "-B", "-m", "synthesis.worker", "--evolving", policy],
        env={"PYTHONHASHSEED": "0", "PYTHONPATH": "research/genesis/phase_zero:research/phase_one"},
        input=data, capture_output=True, timeout=120, check=True,
    )
    return [loads(line) for line in result.stdout.splitlines()]


def run(out, seeds=SEEDS):
    out.mkdir(parents=True, exist_ok=True)
    with (out / "stream.jsonl").open("xb") as records, (out / "stream_measurements.jsonl").open("xb") as times:
        for seed in seeds:
            packet, _ = world(seed)
            snapshots = list(events(packet))
            refs = reference(packet, snapshots)
            for cap in (100, 25):
                trials = [dict(records=rows, limits=dict(packet["limits"], inference=len(rows) * cap // 100))
                          for kind, rows in snapshots]
                for policy in CELLS + ("view",):
                    results = replay(packet, trials, policy)
                    prior = None
                    for step, (trial, ref, result) in enumerate(zip(trials, refs, results, strict=True)):
                        answer = result["answer"]
                        scores = assess(ref, answer, result["withdrawn"], prior)
                        prior = answer
                        key = dict(seed=seed, policy=policy, cap=cap, step=step)
                        work = answer["work"]
                        limits = trial["limits"]
                        row = dict(key, **scores, **work, kind=snapshots[step][0], steps=len(snapshots),
                                   restored=result["restored"], answer_hash=sha256(dumps(answer)),
                                   trial_hash=sha256(dumps(trial)), limit_inference=limits["inference"],
                                   limit_traversal=limits["traversal"])
                        records.write(dumps(row))
                        times.write(dumps(key | result["timing"]))
                        if any(work[k] > limits[k] for k in work):
                            raise ValueError(f"over budget at {key}")
            print(f"Completed public stream {seed}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--seeds", type=int, nargs="+", default=SEEDS)
    args = parser.parse_args()
    run(args.out, args.seeds)
