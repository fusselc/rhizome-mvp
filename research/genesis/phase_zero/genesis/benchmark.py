"""Convenience wrapper: generator, runner and evaluator as three separate processes."""

import argparse
import subprocess
import sys
from pathlib import Path


def main(argv=None):
    parser = argparse.ArgumentParser(prog="genesis.benchmark")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--dev-seed", type=int)
    source.add_argument("--private", action="store_true")
    parser.add_argument("--out", type=Path, required=True, help="new directory for packet, answers and report")
    parser.add_argument("--private-dir", type=Path, required=True, help="new directory for the truth artifact")
    parser.add_argument("--profile", default="baseline", help="difficulty profile, see genesis/private/config.py")
    parser.add_argument("--truth-sha256", help="independently stored hash the truth file must match")
    args = parser.parse_args(argv)

    out, private = args.out.resolve(), args.private_dir.resolve()
    seed = ["--private"] if args.private else ["--dev-seed", str(args.dev_seed)]
    commitment = ["--truth-sha256", args.truth_sha256] if args.truth_sha256 is not None else []
    packet, truth = str(out / "public" / "packet.json"), str(private / "truth.json")
    steps = [
        ["genesis.generator", *seed, "--profile", args.profile,
         "--public-dir", str(out / "public"), "--private-dir", str(private)],
        ["genesis.runner", "--packet", packet, "--answers-dir", str(out / "answers")],
        ["genesis.evaluator", "--packet", packet, "--truth", truth, *commitment,
         "--answers-dir", str(out / "answers"), "--report-dir", str(out / "report")],
    ]  # fmt: skip
    for step in steps:
        code = subprocess.run([sys.executable, "-m", *step]).returncode
        if code:
            return code
    return 0


if __name__ == "__main__":
    sys.exit(main())
