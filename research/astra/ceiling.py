"""Evaluator-only, post hoc upper bound for buying whole laws. See DIAGNOSTIC.md."""

import csv
import sys
from collections import Counter
from itertools import combinations

from genesis.contract.codec import dumps, sha256
from genesis.generator.world import generate
from genesis.oracle.version_space import version_space
from genesis.private.config import make_config

from .summarize import CAPS, SEEDS, STRESS


def requirements(packet, reference):
    rows = {r["id"]: r for r in packet["records"]}
    spaces = {}
    for law in packet["laws"]:
        records = [r for r in rows.values() if r["law"] == law["id"]]
        spaces[law["id"]] = version_space(law["arity"], records, packet["task"]["families"])
    for claim in reference["claims"].values():
        sources = set(claim["sources"])
        needed = {rows[r]["law"] for r in sources}
        taint = {l for l in needed if all(errors & sources for errors in spaces[l].values())}
        if bool(taint) != (claim["status"] == "tainted"):
            raise ValueError("taint reconstruction failed")
        yield needed, taint


def ceilings():
    for seed in SEEDS:
        for profile in STRESS:
            packet, truth = generate(f"dev:{seed}", make_config(profile))
            costs = Counter(r["law"] for r in packet["records"])
            queries = list(requirements(packet, truth["reference"]))
            outcomes = []
            for size in range(len(costs) + 1):
                for subset in combinations(costs, size):
                    bought = set(subset)
                    covered = sum(needed <= bought or bool(taint & bought) for needed, taint in queries)
                    outcomes.append((sum(costs[l] for l in bought), covered))
            for cap in CAPS:
                limit = len(packet["records"]) * int(cap) // 100
                trial = {**packet, "limits": {**packet["limits"], "inference": limit}}
                best = max(n for price, n in outcomes if price <= limit)
                yield seed, profile, cap, sha256(dumps(trial)), best, len(queries)


if __name__ == "__main__":
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(("seed", "profile", "cap", "packet_sha256", "ceiling", "total_claims"))
    writer.writerows(ceilings())
