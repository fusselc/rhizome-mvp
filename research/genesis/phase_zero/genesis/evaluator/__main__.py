"""Evaluator process: the only one that reads both answers and truth.

Exit codes: 0 scored and every answer valid, 1 scored and some answer invalid, 2 refused.
A refusal leaves no report. Every failure up to the last byte of the report is a refusal,
including one this code did not foresee, so a traceback can never be mistaken for code 1.
"""

import argparse
import platform
import re
import shutil
import sys
from pathlib import Path

from ..contract.codec import dumps, sha256
from ..private.truth import refusing
from .manifest import read_run
from .score import MODES, IntegrityError, score_all

BANNER = {
    "development": "SOFTWARE VERIFICATION ONLY - not evidence about reasoning ability",
    "confirmatory": "CONFIRMATORY MODE - the truth file matches the hash that was supplied. Whether that hash was\n"
    "fixed and put out of reach before the run is not something this program can check.",
}


def main(argv=None):
    parser = argparse.ArgumentParser(prog="genesis.evaluator")
    parser.add_argument("--packet", type=Path, required=True)
    parser.add_argument("--truth", type=Path, required=True)
    parser.add_argument("--answers-dir", type=Path, required=True)
    parser.add_argument("--report-dir", type=Path, required=True)
    parser.add_argument("--truth-sha256", help="hash of the original truth file, stored elsewhere before the run")
    parser.add_argument("--mode", choices=MODES, default="development",
                        help="confirmatory: refused without --truth-sha256 and --commitment-ref, and for dev seeds")  # fmt: skip
    parser.add_argument("--commitment-ref", help="where that hash was kept, for readers to check; recorded as given")
    args = parser.parse_args(argv)
    if args.truth_sha256 is not None and not re.fullmatch(r"[0-9a-f]{64}", args.truth_sha256):
        parser.error("--truth-sha256 must be 64 lowercase hex digits")

    try:
        with refusing():
            if args.report_dir.exists():
                raise IntegrityError(f"the report directory already exists: {args.report_dir}")
            packet_bytes, truth_bytes = args.packet.read_bytes(), args.truth.read_bytes()
            run, answers = read_run(args.answers_dir, packet_bytes)
            scores = score_all(packet_bytes, truth_bytes, answers, args.truth_sha256, args.mode, args.commitment_ref)
            # scores.json is reproducible byte for byte; runtime.json holds what varies by machine.
            runtime = {"python": platform.python_version(), "platform": platform.platform(), "run": run}
            files = {"scores.json": dumps(scores), "runtime.json": dumps(runtime)}
            args.report_dir.mkdir(parents=True, exist_ok=False)
            try:
                for name, content in files.items():
                    (args.report_dir / name).write_bytes(content)
            except BaseException:
                shutil.rmtree(args.report_dir, ignore_errors=True)  # half a report is worse than none
                raise
    except IntegrityError as exc:
        print(f"integrity check failed: {exc}", file=sys.stderr)
        return 2

    def show(r):
        return "n/a" if r["value"] is None else f"{r['value']:.3f}"

    print(BANNER[scores["mode"]])
    print(f"mode: {scores['mode']}")
    print(f"truth commitment: {scores['truth_commitment']}" + (f", kept at: {scores['commitment_ref']}" if scores["commitment_ref"] else ""))
    print(f"truth rebuilt from its seed: {scores['truth_regeneration']}")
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
