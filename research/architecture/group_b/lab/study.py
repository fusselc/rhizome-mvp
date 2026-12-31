"""Runs the preregistered studies: python -m lab.study --out DIR (--commit SHA | --debug)

--commit derives the 40 evaluation seeds from the commit that froze the candidates.
--debug uses dev seeds 2001 to 2010, whose results are never evidence.
Everything except cpu.json is reproducible byte for byte.
"""

import argparse
import json
import random
import time
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path

from genesis.contract.codec import dumps
from genesis.contract.families import signature
from genesis.evaluator.score import score
from genesis.generator.world import generate
from genesis.investigators.__main__ import SYSTEMS as PUBLISHED
from genesis.oracle.version_space import label, version_space

from . import static, stream
from .events import make_stream

ALLOWANCES = (100, 5, 2, 1)
RHOS = (0, 10, 30)
MIN_LIVE = 4  # study C looks at events with at least this many live records
PARTS = {
    "rules": ("rule_recovery", "accuracy"),
    "f1": ("conflict_detection", "f1"),
    "records": ("conflict_detection", "label_accuracy"),
    "tracing": ("traceability", "exact"),
    "claims": ("traceability", "claim_status_accuracy"),
}


def eval_seeds(commit, count=40):
    return [int(sha256(f"group-b|{commit}|{i}".encode()).hexdigest()[:12], 16) for i in range(count)]


def name_of(cell):
    return "/".join(cell)


def study_a(seed):
    """Every cell and every published system at every allowance, scored by the harness."""
    packet, truth = generate(f"dev:{seed}")
    systems = {name_of(c): (lambda p, c=c: static.solve(p, *c)) for c in static.CELLS + static.SPREAD_CELLS} | {f"published:{n}": s for n, s in PUBLISHED.items()}
    out = {}
    for allowance in ALLOWANCES:
        limits = {**packet["limits"], "inference": packet["limits"]["inference"] * allowance // 100}
        for name, system in systems.items():
            answer = system({**packet, "limits": limits})
            s = score({**packet, "limits": limits}, truth, dumps(answer))
            verdicts = list(s["rule_recovery"]["verdicts"].values())
            out[f"{allowance}|{name}"] = {
                "valid": s["valid"],
                **{k: [s[a][b]["num"], s[a][b]["den"]] for k, (a, b) in PARTS.items()},
                "wrong": sum(v not in ("correct", "unresolved") for v in verdicts),
                **answer["work"],
            }
    contested = [static.contested([r for r in packet["records"] if r["law"] == law["id"]])[1] for law in packet["laws"]]
    return {"seed": seed, "cells": out, "loss_per_law": contested}


def _oracle(arity, live):
    space = version_space(arity, live)
    return {
        "status": "determined" if len({signature(*rule) for rule in space}) == 1 else "underdetermined",
        "rules": space,
        "labels": {r["id"]: label([r["id"] in v for v in space.values()]) for r in live},
    }


def _meaning(arity, live):
    meanings = {signature(*rule) for rule in version_space(arity, live)}
    return meanings.pop() if len(meanings) == 1 else None


def study_b(seed):
    """Every system on every stream of one world, compared with the oracle after every event."""
    packet, truth = generate(f"dev:{seed}")
    out = {}
    for rho in RHOS:
        totals = {n: {"stream": 0, "audit": 0, "peak_cells": 0, "disagreements": 0} for n in stream.SYSTEMS}
        c = dict.fromkeys(("events", "flat_wrong", "plural_silent", "plural_wrong", "flat_right_while_silent"), 0)
        r_count = dict.fromkeys(("events", "retractions", "resurrecting", "reopened", "audits", "load_bearing"), 0)
        for law in packet["laws"]:
            records = sorted((r for r in packet["records"] if r["law"] == law["id"]), key=lambda r: r["id"])
            hidden = truth["hidden_laws"][law["id"]]["rule"]
            hidden = signature(hidden["family"], hidden["params"])
            systems = {n: make(law["arity"]) for n, make in stream.SYSTEMS.items()}
            live, before = {}, None
            for kind, r in make_stream(f"{seed}|{law['id']}", records, rho):
                live.update({r["id"]: r}) if kind == "add" else live.pop(r["id"])
                want = _oracle(law["arity"], list(live.values()))
                for n, system in systems.items():
                    system.apply(kind, r)
                    totals[n]["disagreements"] += system.report() != want
                    totals[n]["peak_cells"] = max(totals[n]["peak_cells"], system.cells)
                r_count["events"] += 1
                if kind == "retract":
                    r_count["retractions"] += 1
                    r_count["resurrecting"] += bool(set(want["rules"]) - set(before["rules"]))
                    r_count["reopened"] += before["status"] == "determined" and want["status"] == "underdetermined"
                before = want
                if len(live) >= MIN_LIVE:
                    # The oracle lists rules in published order, so min breaks ties as registered.
                    flat = signature(*min(want["rules"], key=lambda rule: len(want["rules"][rule])))
                    plural = signature(*next(iter(want["rules"]))) if want["status"] == "determined" else None
                    c["events"] += 1
                    c["flat_wrong"] += flat != hidden
                    c["plural_silent"] += plural is None
                    c["plural_wrong"] += plural is not None and plural != hidden
                    c["flat_right_while_silent"] += plural is None and flat == hidden
            rows = list(live.values())
            now = _meaning(law["arity"], rows)
            changed = {r["id"]: _meaning(law["arity"], [x for x in rows if x is not r]) != now for r in rows}
            r_count["audits"] += len(changed)
            r_count["load_bearing"] += sum(changed.values())
            for n, system in systems.items():
                totals[n]["stream"] += system.units
                units = system.units
                totals[n]["disagreements"] += system.audit() != changed
                totals[n]["audit"] += system.units - units
                totals[n]["peak_cells"] = max(totals[n]["peak_cells"], system.cells)
        out[str(rho)] = {"systems": totals, "flattening": c, "revision": r_count}
    return {"seed": seed, "rho": out}


CPU_CELLS = [(core, "id", bound) for core in static.CORES for bound in static.BOUNDS] + list(static.SPREAD_CELLS)
REPEATS = 3


def cpu(seed):
    """Best of three CPU times per world and system. Run one world at a time, nothing else running."""
    packet, _ = generate(f"dev:{seed}")
    streams = [
        (law["arity"], make_stream(f"{seed}|{law['id']}", sorted((r for r in packet["records"] if r["law"] == law["id"]), key=lambda r: r["id"]), 10))
        for law in packet["laws"]
    ]

    def revise(make, report):
        for arity, events in streams:
            system = make(arity)
            for kind, r in events:
                system.apply(kind, r)
                if report:
                    system.report()
            system.audit()

    jobs = {f"a|{name_of(c)}": (lambda c=c: static.solve(packet, *c)) for c in CPU_CELLS}
    jobs |= {f"b|{n}": (lambda m=m: revise(m, True)) for n, m in stream.SYSTEMS.items()}
    jobs |= {f"b-without-reports|{n}": (lambda m=m: revise(m, False)) for n, m in stream.SYSTEMS.items()}
    best = {}
    names = list(jobs)
    rng = random.Random(seed)
    for _ in range(REPEATS):
        rng.shuffle(names)  # so that no system always runs first
        for name in names:
            start = time.process_time()
            jobs[name]()
            best[name] = min(best.get(name, 1e9), time.process_time() - start)
    return {"seed": seed, "ms": {n: round(best[n] * 1000, 2) for n in jobs}}


def main():
    parser = argparse.ArgumentParser(prog="lab.study")
    which = parser.add_mutually_exclusive_group(required=True)
    which.add_argument("--commit", help="full hash of the commit that froze the candidates")
    which.add_argument("--debug", action="store_true")
    parser.add_argument("--out", type=Path, required=True, help="new directory")
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--only", choices=("a", "b", "cpu"))
    args = parser.parse_args()
    if args.commit and len(args.commit) != 40:
        parser.error("give the full 40-digit commit hash")
    seeds = list(range(2001, 2011)) if args.debug else eval_seeds(args.commit)
    args.out.mkdir(parents=True, exist_ok=True)
    for name, job in (("a", study_a), ("b", study_b), ("cpu", cpu)):
        if args.only not in (None, name):
            continue
        path = args.out / f"{name}.json"
        if path.exists():
            parser.error(f"refusing to overwrite {path}")
        start = time.time()
        if name == "cpu":
            worlds = [cpu(s) for s in seeds]
        else:
            with ProcessPoolExecutor(args.jobs) as pool:
                worlds = list(pool.map(job, seeds))
        document = {"commit": args.commit, "debug": args.debug, "worlds": worlds}
        path.write_text(json.dumps(document, sort_keys=True, separators=(",", ":")) + "\n")
        print(f"{name}: {len(worlds)} worlds in {time.time() - start:.0f} s")


if __name__ == "__main__":
    main()
