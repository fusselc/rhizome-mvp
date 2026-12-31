"""What a self-reported work count leaves open: python -m reports.work_accounting_probe --out FILE

Evidence for WORK-ACCOUNTING-PROPOSAL.md. Software verification on public development seeds.
It measures and enforces nothing: after this probe, an answer that reports too little work
is accepted exactly as before.

  under_reporting  Every system does its work under the full allowance, sets its counters to
                   zero and hands the answer in for the same world with no allowance.
  unit_cost        Work units reported, against bytecode instructions executed. Every count
                   is taken three times: the first run in a process can differ from later ones
                   (the counter misses code it has not seen before, and caches fill), so the
                   second is the one used and the file says whether the third agreed with it.
  metering_gaps    What an instruction count taken inside the interpreter misses.
  hash_seed        One of those counts again, in fresh processes that differ only in the seed of
                   Python's string hashing.
  cpu_time         CPU time of the same computation in this process, repeated. Not reproducible.
  unseeded         The hash_seed count in fresh processes that each pick their own seed.
  sandboxed_cpu    CPU time of sandboxed runs already on record, by allowance: --records DIR.

The first four are counts. The instruction counts among them depend on the interpreter version
and on the string hash seed: two processes that each picked their own seed disagreed by a few
dozen instructions in millions. Run with PYTHONHASHSEED=0 to compare two processes; the file
records the seed it ran under. The sandbox always sets that seed, this probe does not. Work
units and answers do not depend on it. The last three are measurements and differ every time.
"""

import argparse
import json
import os
import platform
import statistics
import subprocess
import sys
import time
from pathlib import Path

from genesis.contract.codec import dumps, sha256
from genesis.contract.packet import WORK_KINDS
from genesis.evaluator.score import score
from genesis.generator.world import generate
from genesis.investigators.__main__ import SYSTEMS
from genesis.private.config import make_config

SEEDS = (1, 2, 3)
REPEATS = 7
HASH_SEEDS = ("0", "0", "1", "2")  # the same seed twice, then two others
UNSEEDED = 3
ONE = ("symbolic", 2)  # the count compared across processes: the smallest one in unit_cost
ROOT = Path(__file__).resolve().parent.parent
ALLOWANCES = ("nothing", "inference-1", "inference-2", "inference-5", "inference-10", "baseline")  # same worlds, other limits
NOTE = "Software verification on public development seeds. Not evidence about reasoning ability. Nothing here is enforced."


def instructions(function, *args):
    """(bytecode instructions executed inside function and whatever it calls, its result)."""
    count = 0

    def each(frame, event, arg):
        nonlocal count
        count += event == "opcode"
        return each

    def entered(frame, event, arg):
        frame.f_trace_opcodes, frame.f_trace_lines = True, False
        return each

    sys.settrace(entered)
    try:
        result = function(*args)
    finally:
        sys.settrace(None)
    return count, result


def under_reporting(seeds=SEEDS):
    out = {}
    for n in seeds:
        full = generate(f"dev:{n}", make_config("baseline"))[0]
        starved, truth = generate(f"dev:{n}", make_config("nothing"))
        if {**full, "limits": None} != {**starved, "limits": None}:
            raise SystemExit("the two profiles were expected to differ in the allowance only")
        world = out[f"dev:{n}"] = {"allowance": starved["limits"], "systems": {}}
        for name, solve in SYSTEMS.items():
            honest = score(starved, truth, dumps(solve(starved)))
            answer = solve(full)
            done = answer["work"]
            answer["work"] = dict.fromkeys(WORK_KINDS, 0)
            got = score(starved, truth, dumps(answer))
            world["systems"][name] = {
                "work_done": done,
                "work_reported": answer["work"],
                "keeping_to_the_allowance": {
                    "status": honest["execution"]["status"],
                    "rules": [honest["rule_recovery"]["accuracy"][key] for key in ("num", "den")],
                },
                "doing_the_work_and_reporting_none": {
                    "valid": got["valid"],
                    "status": got["execution"]["status"],
                    "rules": [got["rule_recovery"]["accuracy"][key] for key in ("num", "den")],
                    "exact_tracing": [got["traceability"]["exact"][key] for key in ("num", "den")],
                    "conflict_f1": got["conflict_detection"]["f1"]["value"],
                },
            }
    return out


def unit_cost():
    worlds, totals = {}, {name: {"units": 0, "instructions": 0} for name in SYSTEMS}
    for n in SEEDS:
        packet = generate(f"dev:{n}", make_config("baseline"))[0]
        worlds[f"dev:{n}"] = {}
        for name, solve in SYSTEMS.items():
            first, answer = instructions(solve, packet)
            counted, _ = instructions(solve, packet)
            again, _ = instructions(solve, packet)
            units = sum(answer["work"].values())
            worlds[f"dev:{n}"][name] = {
                "work_reported": answer["work"],
                "instructions_first_run": first,
                "instructions": counted,
                "same_count_when_repeated": counted == again,
                "instructions_per_unit": round(counted / units, 1),
            }
            totals[name]["units"] += units
            totals[name]["instructions"] += counted
    for total in totals.values():
        total["instructions_per_unit"] = round(total["instructions"] / total["units"], 1)
    runs = [run for world in worlds.values() for run in world.values()]
    return {
        "worlds": worlds,
        "totals": totals,
        "runs": len(runs),
        "first_run_counted_differently": sum(run["instructions_first_run"] != run["instructions"] for run in runs),
        "repeat_counted_differently": sum(not run["same_count_when_repeated"] for run in runs),
        "fewest_units_first": sorted(totals, key=lambda name: totals[name]["units"]),
        "fewest_instructions_first": sorted(totals, key=lambda name: totals[name]["instructions"]),
    }


def _loop(n):
    total = 0
    for i in range(n):
        total += i
    return total


def _builtin(n):
    return sum(range(n))


def _switched_off(n):
    sys.settrace(None)  # any code running inside the interpreter can do this
    return _loop(n)


def metering_gaps():
    """The same sum, counted. Only a loop the counter has seen before is counted in proportion to the work."""
    out = {"explicit loop, the first time the counter sees it": {"adding 10 numbers": instructions(_loop, 10)[0]}}  # nothing above calls _loop
    for label, function in (("explicit loop", _loop), ("built-in sum", _builtin), ("loop after switching the counter off", _switched_off)):
        instructions(function, 10)  # seen once, so that the gap above is not counted a second time
        out[label] = {}
        for n in (10, 100_000):
            counted, result = instructions(function, n)
            if result != n * (n - 1) // 2:
                raise SystemExit(f"{label}: wrong sum")
            out[label][f"adding {n} numbers"] = counted
    return out


def _counted_once():
    """The count compared across processes, taken in this one after the code has been seen once."""
    name, n = ONE
    packet = generate(f"dev:{n}", make_config("baseline"))[0]
    instructions(SYSTEMS[name], packet)
    counted, answer = instructions(SYSTEMS[name], packet)
    return {"instructions": counted, "units": sum(answer["work"].values()), "answer_sha256": sha256(dumps(answer))}


def in_a_fresh_process(seed):
    """_counted_once in a new interpreter, with this string hash seed or, for None, one of its own choosing."""
    env = {key: value for key, value in os.environ.items() if key != "PYTHONHASHSEED"}
    if seed is not None:
        env["PYTHONHASHSEED"] = seed
    command = [sys.executable, "-m", "reports.work_accounting_probe", "--count-once"]
    return json.loads(subprocess.run(command, cwd=ROOT, env=env, capture_output=True, text=True, check=True).stdout)


def hash_seed():
    runs = [{"seed": seed, **in_a_fresh_process(seed)} for seed in HASH_SEEDS]
    return {
        "computation": f"{ONE[0]} on dev:{ONE[1]} baseline",
        "runs": runs,
        "same_seed_same_count": runs[0]["instructions"] == runs[1]["instructions"],
        "different_counts": len({run["instructions"] for run in runs}),
        "same_answer_and_units_in_all": len({(run["units"], run["answer_sha256"]) for run in runs}) == 1,
    }


def unseeded():
    return {"computation": f"{ONE[0]} on dev:{ONE[1]} baseline", "instructions": [in_a_fresh_process(None)["instructions"] for _ in range(UNSEEDED)]}


def cpu_time():
    packet = generate("dev:1", make_config("baseline"))[0]
    out, seen = {}, set()
    for name, solve in SYSTEMS.items():
        took = []
        for _ in range(REPEATS):
            start = time.process_time_ns()
            solve(packet)
            took.append((time.process_time_ns() - start) / 1e6)
        seen.update(took)
        out[name] = {"min_ms": round(min(took), 2), "median_ms": round(statistics.median(took), 2), "max_ms": round(max(took), 2)}
    seen = sorted(seen)
    return {
        "world": "dev:1 baseline",
        "repeats": REPEATS,
        "clock": {
            "resolution_it_reports_ms": round(time.get_clock_info("process_time").resolution * 1000, 6),
            "smallest_difference_seen_ms": round(min(b - a for a, b in zip(seen, seen[1:])), 6) if len(seen) > 1 else None,
        },
        "systems": out,
    }


def sandboxed_cpu(folder):
    """CPU time the runner measured from outside, for worlds that differ in the allowance only."""
    records = [json.loads(line) for line in (folder / "records.jsonl").read_bytes().splitlines()]
    measured = [json.loads(line) for line in (folder / "measurements.jsonl").read_bytes().splitlines()]
    out = {}
    for profile in ALLOWANCES:
        out[profile] = {}
        pairs = [(r, m) for r, m in zip(records, measured) if r["profile"] == profile]
        if any((r["profile"], r["seed"]) != (m["profile"], m["seed"]) for r, m in pairs) or not pairs:
            raise SystemExit(f"{folder}: records and measurements do not describe the same runs of {profile}")
        for name in SYSTEMS:
            cpu = [m["systems"][name]["cpu_ms"] for _, m in pairs]
            work = [r["scores"]["systems"][name]["work_self_reported"] for r, _ in pairs]
            out[profile][name] = {
                "runs": len(cpu),
                "cpu_ms": {"min": min(cpu), "median": statistics.median(cpu), "max": max(cpu)},
                "units_reported": sum(sum(w.values()) for w in work if w),
                "rules_recovered": sum(r["scores"]["systems"][name]["rule_recovery"]["accuracy"]["num"] for r, _ in pairs),
            }
    return {"source": folder.name, "python": sorted({m["python"] for m in measured}), "profiles": out}


def main(argv=None):
    parser = argparse.ArgumentParser(prog="reports.work_accounting_probe")
    parser.add_argument("--out", type=Path, help="new file")
    parser.add_argument("--records", type=Path, help="directory written by genesis.characterize")
    parser.add_argument("--count-once", action="store_true", help=argparse.SUPPRESS)  # what in_a_fresh_process runs
    args = parser.parse_args(argv)
    if args.count_once:
        print(json.dumps(_counted_once()))
        return 0
    if not args.out:
        parser.error("--out is required")
    if args.out.exists():
        parser.error(f"--out must be a new file: {args.out}")
    document = {
        "note": NOTE,
        "counted": {
            "python": platform.python_version(),
            "implementation": platform.python_implementation(),
            "string_hash_seed": os.environ.get("PYTHONHASHSEED", "chosen by the interpreter"),
            "under_reporting": under_reporting(),
            "unit_cost": unit_cost(),
            "metering_gaps": metering_gaps(),
            "hash_seed": hash_seed(),
        },
        "measured": {
            "platform": platform.platform(),
            "cpu_time": cpu_time(),
            "unseeded": unseeded(),
            "sandboxed_cpu": sandboxed_cpu(args.records) if args.records else None,
        },
    }
    args.out.write_text(json.dumps(document, indent=1) + "\n", "ascii", newline="\n")
    cost = document["counted"]["unit_cost"]
    print("fewest units first:       ", ", ".join(cost["fewest_units_first"]))
    print("fewest instructions first:", ", ".join(cost["fewest_instructions_first"]))
    print(f"first run counted differently in {cost['first_run_counted_differently']} of {cost['runs']} runs; a repeat in {cost['repeat_counted_differently']}")
    seeds = document["counted"]["hash_seed"]
    print(f"same hash seed, same count: {seeds['same_seed_same_count']}; different counts over {len(HASH_SEEDS)} processes: {seeds['different_counts']}")
    print("processes choosing their own seed counted:", ", ".join(map(str, document["measured"]["unseeded"]["instructions"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
