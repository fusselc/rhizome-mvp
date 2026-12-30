"""Evaluator process: the only one that reads both answers and truth."""

import argparse
import platform
import sys
from pathlib import Path

from ..contract.codec import dumps, loads, sha256
from .score import IntegrityError, score_all


def main(argv=None):
    parser = argparse.ArgumentParser(prog="genesis.evaluator")
    parser.add_argument("--packet", type=Path, required=True)
    parser.add_argument("--truth", type=Path, required=True)
    parser.add_argument("--answers-dir", type=Path, required=True)
    parser.add_argument("--report-dir", type=Path, required=True)
    args = parser.parse_args(argv)

    packet_bytes = args.packet.read_bytes()
    run = loads((args.answers_dir / "run.json").read_bytes())
    answers = {}
    for name, entry in run["systems"].items():
        stdout = (args.answers_dir / f"{name}.json").read_bytes()
        if sha256(stdout) != entry["answer_sha256"]:
            print(f"{name}: answer changed after the run", file=sys.stderr)
            return 2
        if entry["outcome"] != "ok":
            stdout = b""
        answers[name] = (stdout, (args.answers_dir / f"{name}.stderr").read_bytes())
    if run["packet_sha256"] != sha256(packet_bytes):
        print("answers were produced from a different packet", file=sys.stderr)
        return 2
    try:
        scores = score_all(packet_bytes, loads(args.truth.read_bytes()), answers)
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
    print(f"{'system':9} {'conflict F1':>11} {'trace exact':>11} {'rules':>6} {'work':>8}  valid")
    for name, s in scores["systems"].items():
        print(
            f"{name:9} {show(s['conflict_detection']['f1']):>11} {show(s['traceability']['exact']):>11} "
            f"{show(s['rule_recovery']['accuracy']):>6} {s['work_units_self_reported']:>8}  {s['valid']}"
        )
    print(f"scores {sha256(dumps(scores))}")
    return 0 if all(s["valid"] for s in scores["systems"].values()) else 1


if __name__ == "__main__":
    sys.exit(main())
