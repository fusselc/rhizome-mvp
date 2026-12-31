"""Evaluator process: the only one that reads both answers and truth."""

import argparse
import platform
import re
import sys
from pathlib import Path

from ..contract.codec import dumps, sha256
from .manifest import read_run
from .score import IntegrityError, score_all


def main(argv=None):
    parser = argparse.ArgumentParser(prog="genesis.evaluator")
    parser.add_argument("--packet", type=Path, required=True)
    parser.add_argument("--truth", type=Path, required=True)
    parser.add_argument("--answers-dir", type=Path, required=True)
    parser.add_argument("--report-dir", type=Path, required=True)
    parser.add_argument("--truth-sha256", help="hash of the original truth file, stored elsewhere before the run")
    args = parser.parse_args(argv)
    if args.truth_sha256 is not None and not re.fullmatch(r"[0-9a-f]{64}", args.truth_sha256):
        parser.error("--truth-sha256 must be 64 lowercase hex digits")

    packet_bytes, truth_bytes = args.packet.read_bytes(), args.truth.read_bytes()
    try:
        run, answers = read_run(args.answers_dir, packet_bytes)
        scores = score_all(packet_bytes, truth_bytes, answers, args.truth_sha256)
    except IntegrityError as exc:
        print(f"integrity check failed: {exc}", file=sys.stderr)
        return 2

    args.report_dir.mkdir(parents=True, exist_ok=False)
    # scores.json is reproducible byte for byte; runtime.json holds what varies by machine.
    (args.report_dir / "scores.json").write_bytes(dumps(scores))
    runtime = {"python": platform.python_version(), "platform": platform.platform(), "run": run}
    (args.report_dir / "runtime.json").write_bytes(dumps(runtime))

    def show(r):
        return "n/a" if r["value"] is None else f"{r['value']:.3f}"

    print("SOFTWARE VERIFICATION ONLY - not evidence about reasoning ability")
    print(f"truth commitment: {scores['truth_commitment']}")
    print(f"{'system':16} {'conflict F1':>11} {'trace exact':>11} {'rules':>6} {'inference':>9} {'traversal':>9}  execution")
    for name, s in scores["systems"].items():
        work = s["work_self_reported"] or {"inference": "n/a", "traversal": "n/a"}
        print(
            f"{name:16} {show(s['conflict_detection']['f1']):>11} {show(s['traceability']['exact']):>11} "
            f"{show(s['rule_recovery']['accuracy']):>6} {work['inference']:>9} {work['traversal']:>9}  "
            + s["execution"]["status"]
            + (f" ({s['execution']['reason']})" if s["execution"]["reason"] else "")
        )
    print(f"scores {sha256(dumps(scores))}")
    return 0 if all(s["valid"] for s in scores["systems"].values()) else 1


if __name__ == "__main__":
    sys.exit(main())
