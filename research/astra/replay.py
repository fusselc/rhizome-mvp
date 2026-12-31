"""Reconstruct any one public observation, verify both recorded hashes and show the answer."""

import argparse
import json
from pathlib import Path

from genesis.contract.codec import dumps, loads, sha256
from genesis.contract.packet import SYSTEMS
from genesis.evaluator.score import score
from genesis.generator.world import generate
from genesis.private.config import make_config
from genesis.private.truth import check_truth
from genesis.runner.sandbox import run_isolated

from .study import PROFILES, assess, staging
from .summarize import ALL, CAPS, SEEDS, load


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("seed", type=int, choices=SEEDS)
    parser.add_argument("profile", choices=PROFILES)
    parser.add_argument("cap", choices=("stock", *CAPS))
    parser.add_argument("policy", choices=ALL)
    args = parser.parse_args()
    key = (args.seed, args.profile, args.cap)
    data = load(Path(__file__).with_name("results"))
    if key not in data:
        parser.error("this profile and cap were never paired")
    row = data[key][args.policy]
    original, truth = generate(f"dev:{args.seed}", make_config(args.profile))
    packet, truth = check_truth(dumps(original), dumps(truth))
    if args.cap != "stock":
        packet["limits"]["inference"] = len(packet["records"]) * int(args.cap) // 100
    encoded = dumps(packet)
    if sha256(encoded) != row["packet_sha256"]:
        raise ValueError("packet differs from original run")
    control, astra = staging()
    module, files = ("genesis.investigators", control) if args.policy in SYSTEMS else ("solver", astra)
    result = run_isolated(encoded, module, [args.policy], files)
    counts = assess(packet, truth, result, key[1:] == ("baseline", "stock"))
    if sha256(result["stdout"]) != row["answer_sha256"] or any(row[k] != v for k, v in counts.items()):
        raise ValueError("answer or scores differ from original run")
    print(json.dumps({"answer": loads(result["stdout"]), "scores": score(packet, truth, result["stdout"])},
                     indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
