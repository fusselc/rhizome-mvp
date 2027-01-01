"""Where each Rhizome assumption, and our own design, stops working.

    python3 -m challenger.limits --seeds results/seeds.json --out results/limits.json

The eight conditions of the brief, on controlled public cases. Verdicts about right and wrong
here use the hidden rule of our own cases, not the official reference, because the reference
takes the fault bound for granted.
"""

import argparse
import gc
import json
import os
import statistics
import time
import tracemalloc
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache

from . import harness, history
from .bakeoff import in_fork
from .cases import derivations, law_case, with_copies
from .events import events
from .kernels.consensus import Consensus
from .kernels.counts import Counts, at_most, carry
from .kernels.space import _space, space_for
from .solver import Case, joint
from .stream import CountsStream

from genesis.contract.families import FAMILIES, enumerate_family, predict, signature
from genesis.contract.packet import MAX_FAULTS
from genesis.generator.world import generate
from genesis.private.config import make_config

LAWS = 400  # laws per cell in the experiments that only count answers


def filled(case, records=None):
    kernel = Counts(case["arity"])
    for r in case["records"] if records is None else records:
        kernel.add(r)
    return kernel


def mistakes(labels, false):
    """(wrong definite labels, definite labels)"""
    wrong = sum((rid in false) != (v == "contradictory") for rid, v in labels.items() if v != "undetermined")
    return wrong, sum(v != "undetermined" for v in labels.values())


def _add(table, key, row):
    old = table.setdefault(key, dict.fromkeys(row, 0))
    for name, value in row.items():
        old[name] += value


# -- an unknown fault bound --------------------------------------------------------------------


def unknown_bound():
    """True faults 0 to 5 against an assumed bound 0 to 5, and against a bound read off the data."""
    table = {}
    for faults in range(6):
        for i in range(LAWS):
            case = law_case(f"bound|{faults}|{i}", faults)
            kernel, truth = filled(case), signature(*case["rule"])
            least = next(k for k in range(20) if kernel.within(k))
            for name, k in [(str(k), k) for k in range(6)] + [("least", least), ("least+1", least + 1)]:
                status, rules, labels = kernel.report(k)
                wrong, definite = mistakes(labels, case["false"])
                _add(table, f"{faults}|{name}", {
                    "laws": 1, "alarm": status == "empty", "records": len(case["records"]),
                    "definite": definite, "wrong": wrong, "laws_with_wrong": wrong > 0,
                    "settled": status == "determined",
                    "settled_wrong": status == "determined" and signature(*rules[0]) != truth,
                })
    return table


def bound_savings(seed):
    """Group B's own search, unmodified, with its bound constant set to k. Units per variant."""
    static = history.group_b("static")
    packet, _ = generate(f"dev:{seed}")
    out = {}
    for k in range(5):
        static.MAX_FAULTS = k
        for bound in ("flat", "reorder", "constraint"):
            out[f"{k}|{bound}"] = static.solve(packet, "early", "id", bound)["work"]["inference"]
    static.MAX_FAULTS = MAX_FAULTS
    out["records"] = len(packet["records"])
    return out


# -- correlated evidence -----------------------------------------------------------------------


def per_source(case, k):
    """Labels when a rule is charged once per source it contradicts, not once per record."""
    space = space_for(case["arity"])
    missed = {r["id"]: space.missed(r) for r in case["records"]}
    sources, planes = {}, []
    for rid, bitmap in missed.items():
        sources[case["source"][rid]] = sources.get(case["source"][rid], 0) | bitmap
    for bitmap in sources.values():
        carry(planes, bitmap)
    admissible = at_most(planes, k, space.valid)
    if not admissible:
        return {}
    return {rid: "consistent" if not admissible & m else "contradictory" if not admissible & ~m
            else "undetermined" for rid, m in missed.items()}


def copied_evidence():
    """One wrong source in m copies, on top of records that are all right, with the bound at 2.

    The withdrawal rows take out the one record that was recognised as false. Its copies stay.
    """
    table = {}
    for size in (None, 5):
        for copies in range(1, 7):
            for i in range(LAWS):
                seed = f"copies|{size}|{i}"
                case = with_copies(law_case(seed, 0, n=size), seed, copies)
                truth = signature(*case["rule"])
                kernel = filled(case)
                status, rules, labels = kernel.report(MAX_FAULTS)
                wrong, definite = mistakes(labels, case["false"])
                fixed = per_source(case, MAX_FAULTS)
                fixed_wrong, fixed_definite = mistakes(fixed, case["false"])
                admissible = kernel.within(MAX_FAULTS)
                row = {
                    "laws": 1, "records": len(case["records"]), "alarm": status == "empty",
                    "true_rule_excluded": not admissible & kernel.space.equal_to(case["rule"]),
                    "definite": definite, "wrong": wrong, "laws_with_wrong": wrong > 0,
                    "settled_wrong": status == "determined" and signature(*rules[0]) != truth,
                    "fixed_definite": fixed_definite, "fixed_wrong": fixed_wrong,
                    "fixed_laws_with_wrong": fixed_wrong > 0,
                }
                gone = next(r for r in case["records"] if r["id"] in case["false"])
                kernel.retract(gone)
                _, _, after = kernel.report(MAX_FAULTS)
                row["after_withdrawal_laws_with_wrong"] = mistakes(after, case["false"])[0] > 0
                _add(table, f"{size or 'official'}|{copies}", row)
    return table


# -- abstention --------------------------------------------------------------------------------

FAULT_RATE, FAULT_SPREAD = 0.1, 16  # fixed in advance: one record in ten, spread over 16 values


def chance_false(kernel, records, k):
    """Posterior probability that each record is false, over the admissible rules.

    Prior: each family equally likely, then each parameter setting. A true record is uniform
    within its tolerance; a false one is spread over FAULT_SPREAD values.
    """
    rules = list(kernel.space.members(kernel.within(k)))
    total, false = 0.0, dict.fromkeys(kernel.missed, 0.0)
    for rule in rules:
        weight, misses = 1 / _size(rule[0]), []
        for r in records:
            if abs(predict(*rule, r["inputs"]) - r["value"]) > r["tolerance"]:
                weight *= FAULT_RATE / FAULT_SPREAD
                misses.append(r["id"])
            else:
                weight *= (1 - FAULT_RATE) / (2 * r["tolerance"] + 1)
        total += weight
        for rid in misses:
            false[rid] += weight
    return {rid: w / total for rid, w in false.items()}


@lru_cache(maxsize=None)
def _size(family):
    return sum(1 for _ in enumerate_family(family))


THRESHOLDS = (0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 0.99)


def _tally():
    zero = dict.fromkeys(map(str, THRESHOLDS), 0)
    return {"records": 0, "undetermined": 0, "laws": 0, "open_laws": 0, "strict_wrong": 0,
            "answered": dict(zero), "wrong": dict(zero)}


def _abstain(out, case):
    kernel = filled(case)
    status, _, labels = kernel.report(MAX_FAULTS)
    out["laws"] += 1
    out["open_laws"] += status == "underdetermined"
    out["records"] += len(labels)
    out["strict_wrong"] += mistakes(labels, case["false"])[0]
    waiting = [rid for rid, v in labels.items() if v == "undetermined"]
    out["undetermined"] += len(waiting)
    if waiting:
        odds = chance_false(kernel, case["records"], MAX_FAULTS)
        for t in THRESHOLDS:
            for rid in waiting:
                if max(odds[rid], 1 - odds[rid]) >= t:
                    out["answered"][str(t)] += 1
                    out["wrong"][str(t)] += (odds[rid] >= 0.5) != (rid in case["false"])


def abstention():
    """What strict semantics leaves open, and what a posterior threshold would answer."""
    out = _tally()
    for i in range(3 * LAWS):
        _abstain(out, law_case(f"abstain|{i}", i % 3))
    return out


def abstention_official(seed):
    """The same on official worlds, where the prior was not chosen by whoever built the cases."""
    out = _tally()
    for profile in ("baseline", "faults-max", "open-common"):
        packet, truth = generate(f"dev:{seed}", make_config(profile))
        for law in packet["laws"]:
            records = [r for r in packet["records"] if r["law"] == law["id"]]
            false = {r["id"] for r in records if truth["hidden_records"][r["id"]]["injected"]}
            _abstain(out, {"arity": law["arity"], "records": records, "false": false})
    return out


# -- withdrawal --------------------------------------------------------------------------------


def withdrawal(seed):
    """Half the records are read by the adaptive arm. Then each record it used is withdrawn."""
    from . import schedule

    packet, _ = generate(f"dev:{seed}")
    partial = Case(packet)
    schedule.run(partial, "adaptive", len(packet["records"]) // 2)
    whole = Case(packet)
    for rid in whole.law_of:
        whole.read(rid)
    out = dict.fromkeys(("verdicts", "pairs", "stale", "own_pairs", "own_stale", "withdrawals",
                         "withdrawals_with_stale", "laws_settled", "reopened_fixed", "reopened_lowered"), 0)
    cached = {cid: partial.status(cid) for cid in partial.roots}
    cached = {cid: v for cid, v in cached.items() if v != "unresolved"}
    out["verdicts"] = len(cached)
    for lid, law in partial.laws.items():
        for rid in list(law.view.missed):
            view = whole.laws[lid].view
            record = whole.laws[lid].records[rid]
            view.retract(record)
            whole.laws[lid]._bounds = None
            stale = 0
            for cid, verdict in cached.items():
                roots = partial.roots[cid]
                if lid not in roots:
                    continue
                own = rid in roots[lid]
                left = {other: ids - {rid} for other, ids in roots.items() if ids - {rid}}
                now = joint([whole.laws[other].touch(ids) for other, ids in left.items()]) if left else verdict
                out["own_pairs" if own else "pairs"] += 1
                out["own_stale" if own else "stale"] += now != verdict
                stale += now != verdict and not own
            out["withdrawals"] += 1
            out["withdrawals_with_stale"] += stale > 0
            view.add(record)
            whole.laws[lid]._bounds = None
    for law in whole.laws.values():
        status, _, labels = law.view.report(MAX_FAULTS)
        for rid, v in labels.items():
            if status == "determined" and v == "contradictory":
                out["laws_settled"] += 1
                law.view.retract(law.records[rid])
                out["reopened_fixed"] += law.view.report(MAX_FAULTS)[0] != "determined"
                out["reopened_lowered"] += law.view.report(MAX_FAULTS - 1)[0] != "determined"
                law.view.add(law.records[rid])
    return out


# -- graph cost --------------------------------------------------------------------------------


def trace_cost(system, seed, size):
    """CPU milliseconds to find and write out every source chain of every query."""
    from genesis.investigators import graph_core, rhizome, symbolic, table
    from genesis.investigators.common import Meter, trace_queries

    packet = derivations(seed, size)
    meter = Meter(10**12)
    case = Case(packet)  # only its tracing is timed, and it is run again from nothing
    case.traversal = 0
    start = time.process_time()
    if system.startswith("counts"):
        case.hops = case._trace(packet["limits"]["traversal"])
        chains = {cid: {} if system == "counts-sets" else {rid: case.chain(cid, rid) for rid in case.hops[cid]}
                  for cid in packet["queries"]}
    elif system == "table":
        chains = trace_queries(packet, table._tracer(packet), meter)
    elif system == "symbolic":
        chains = trace_queries(packet, symbolic._tracer(packet), meter)
    elif system == "graph":
        chains = trace_queries(packet, graph_core._tracer(packet, {}), meter)
    else:
        tension = graph_core.record_tension(packet, rhizome.typed_weights, meter)
        nodes = {**tension, **graph_core.claim_tension(packet, tension, meter)}
        chains = trace_queries(packet, graph_core._tracer(packet, nodes), meter)
    spent = 1000 * (time.process_time() - start)
    return spent, sum(len(c) for c in chains.values()), sum(len(p) for c in chains.values() for p in c.values())


def graph_cost():
    rows = {}
    for size in (200, 500, 1000, 2000, 5000):
        for system in ("counts", "counts-sets", "table", "symbolic", "graph", "rhizome"):
            runs = [[in_fork(trace_cost, system, seed, size) for _ in range(3)] for seed in range(3)]
            rows[f"{size}|{system}"] = {
                "cpu_ms": statistics.median(statistics.median(r[0] for r in per_seed) for per_seed in runs),
                "sources": sum(per_seed[0][1] for per_seed in runs),
                "chain_steps": sum(per_seed[0][2] for per_seed in runs),
            }
    return rows


# -- growth of dependency records --------------------------------------------------------------


def stream_system(name):
    return CountsStream if name == "counts" else history.group_b("stream").SYSTEMS[name]


def growth_cost(name, n, traced):
    """CPU milliseconds per event, or traced KiB held at the end, for laws of n records."""
    make = stream_system(name)
    cases = [(c["arity"], list(events(c["records"], 0.1, f"growth|{n}|{i}")))
             for i, c in enumerate(law_case(f"growth|{n}|{i}", 2, n=n, arity=1 + i % 2) for i in range(4))]
    if traced:
        gc.collect()
        tracemalloc.start()
    start, count, held = time.process_time(), 0, []
    for arity, stream in cases:
        system = make(arity)
        for kind, r in stream:
            system.apply(kind, r)
            count += 1
        held.append(system)
    if traced:
        gc.collect()
        return tracemalloc.get_traced_memory()[0] / 1024 / len(held)
    return 1000 * (time.process_time() - start) / count


def growth():
    rows = {}
    for n in (10, 20, 40, 80, 160):
        for name in ("counts", "ledger", "view", "live", "recompute"):
            rows[f"{n}|{name}"] = {
                "event_ms": statistics.median(in_fork(growth_cost, name, n, False) for _ in range(3)),
                "held_kib": in_fork(growth_cost, name, n, True),
            }
    return rows


# -- our own limit: the size of the hypothesis space -------------------------------------------

FACTORS = {1: (1, 1), 2: (2, 1), 4: (2, 2), 8: (4, 2), 16: (4, 4), 32: (8, 4), 64: (8, 8)}


def scale_families(s):
    """Widen every range except the last parameter's, in this process only. Modular stays."""
    first, second = FACTORS[s]
    _space.cache_clear()  # spaces built by a parent process have the published ranges

    def wider(spec, factor):
        name, low, high = spec
        width = (high - low + 1) * factor
        return (name, low, high) if factor == 1 else (name, -(width // 2), width - width // 2 - 1)

    for name, factors in (("affine", (s,)), ("quadratic", (first, second)), ("threshold", (1, s)),
                          ("affine2", (first, second)), ("gated", (1, s))):
        arity, spec = FAMILIES[name]
        FAMILIES[name] = arity, (*(wider(p, f) for p, f in zip(spec, factors)), spec[-1])


def _scaled_cases(s, count):
    scale_families(s)
    return [law_case(f"scale|{i}", i % 3, arity=1 + i % 2) for i in range(count)]


def scaled_agreement(s):
    """(size of the one-input space, label disagreements between the two kernels)"""
    wrong = 0
    for case in _scaled_cases(s, 8):
        a, b = Counts(case["arity"]), Consensus(case["arity"])
        for r in case["records"]:
            a.add(r)
            b.add(r)
        first, second = a.report(MAX_FAULTS), b.report(MAX_FAULTS)
        wrong += (first[0], first[2]) != (second[0], second[2])
    return space_for(1).rules, wrong


def scale_cost(s):
    """CPU milliseconds per law over forty laws, building the indexes included. Best of three."""
    cases, out = _scaled_cases(s, 40), {}
    for _ in range(3):
        for name, make in (("counts", Counts), ("consensus", Consensus)):
            _space.cache_clear()
            start = time.process_time()
            for case in cases:
                kernel = make(case["arity"])
                for r in case["records"]:
                    kernel.add(r)
                kernel.report(MAX_FAULTS)
            spent = 1000 * (time.process_time() - start) / len(cases)
            out[name] = min(spent, out.get(name, spent))
    return out


def scale():
    rows = {}
    for s in FACTORS:
        size, wrong = in_fork(scaled_agreement, s)
        rows[str(s)] = {"one_input_rules": size, "disagreements": wrong, **in_fork(scale_cost, s)}
    return rows


# -- running -----------------------------------------------------------------------------------

COUNTED = {"unknown_bound": unknown_bound, "copied_evidence": copied_evidence, "abstention": abstention}
PER_WORLD = {"bound_savings": bound_savings, "withdrawal": withdrawal,
             "abstention_official": abstention_official}
TIMED = {"graph_cost": graph_cost, "growth": growth, "scale": scale}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", required=True, help="the file written by challenger.seeds")
    parser.add_argument("--out", required=True)
    parser.add_argument("--only", nargs="*", default=[*COUNTED, *PER_WORLD, *TIMED])
    args = parser.parse_args()
    with open(args.seeds, encoding="utf-8") as f:
        plan = json.load(f)
    seeds = plan["seeds"]
    os.environ["CHALLENGER_SALT"] = plan["commit"]  # before any worker starts
    out = {}
    with ProcessPoolExecutor() as pool:
        jobs = {name: pool.submit(run) for name, run in COUNTED.items() if name in args.only}
        worlds = {name: pool.map(run, seeds) for name, run in PER_WORLD.items() if name in args.only}
        out.update({name: job.result() for name, job in jobs.items()})
        out.update({name: [{"seed": s, **row} for s, row in zip(seeds, rows)] for name, rows in worlds.items()})
    for name, run in TIMED.items():  # one at a time, nothing else running
        if name in args.only:
            out[name] = run()
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
        f.write("\n")


if __name__ == "__main__":
    main()
