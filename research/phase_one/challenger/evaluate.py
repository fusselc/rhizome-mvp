"""The preregistered evaluation against the historical systems.

    python3 -m challenger.evaluate PART --seeds results/seeds.json --out results

PART is one of full, footprint, warm, warm_indexed, clash, budget, settle, allowance, stream,
exact, memory. Each writes one JSON file. full, warm, warm_indexed, clash and stream are timings
and should run with nothing else running.
"""

import argparse
import gc
import json
import os
import statistics
import subprocess
import sys
import tempfile
import time
import tracemalloc
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

from . import harness, history, staging
from .bakeoff import in_fork
from .kernels.space import space_for
from .limits import stream_system
from .solver import ARMS, solve

from genesis.contract.codec import dumps, loads
from genesis.contract.packet import SYSTEMS, validate_packet
from genesis.evaluator.score import score
from genesis.generator.world import generate
from genesis.private.config import make_config
from genesis.runner.sandbox import run_isolated
from genesis.runner.staging import investigator_files

STRESS = ("baseline", "faults-none", "faults-max", "open-common", "chains-deep")  # Group A's
CAPS = (25, 50, 75)
REPEATS = 5
ASTRA = ("cheap", "popular", "adaptive", "shuffled", "wait", "plan", "prefix", "frontier", "masked")
CELLS = ("table/id/constraint", "early/id/constraint", "early/id/constraint+spread", "graph/id/constraint")
STREAMS = ("recompute", "live", "view", "ledger", "counts")
RHOS = (0, 10, 30)

# -- drivers staged next to the historical code; none of it is edited -------------------------

MAIN = """import sys
from genesis.contract.codec import dumps, loads
from genesis.contract.packet import validate_packet
packet = validate_packet(loads(sys.stdin.buffer.read()))
"""
FLOOR = MAIN + """from genesis.contract.answer import ANSWER_SCHEMA
sys.stdout.buffer.write(dumps({"schema": ANSWER_SCHEMA, "work": {"inference": 0, "traversal": 0},
    "laws": {law["id"]: {"status": "unresolved"} for law in packet["laws"]},
    "records": {r["id"]: "unresolved" for r in packet["records"]},
    "claims": {c: {"status": "unresolved", "sources": {}} for c in packet["queries"]}}))
"""
CACHED = MAIN + """from functools import lru_cache
from genesis.investigators import common, graph_core, symbolic, table, table_conflict
from genesis.investigators.__main__ import SYSTEMS
prefixes, signature = (lru_cache(maxsize=None)(f) for f in (common.prefixes, common.signature))
for module in (common, graph_core, symbolic, table, table_conflict):
    for name, fast in (("prefixes", prefixes), ("signature", signature)):
        if hasattr(module, name):
            setattr(module, name, fast)
sys.stdout.buffer.write(dumps(SYSTEMS[sys.argv[1]](packet)))
"""
CELL = MAIN + """from lab.static import solve
sys.stdout.buffer.write(dumps(solve(packet, *sys.argv[1].split("/"))))
"""


@lru_cache(maxsize=None)
def stage(kind):
    files = investigator_files()
    if kind == "floor":
        return {**{p: t for p, t in files.items() if "/investigators/" not in p}, "floor.py": FLOOR}
    if kind == "cached":
        return {**files, "cached.py": CACHED}
    if kind == "cell":
        # Its package file only looks for the harness next to the repository, which the sandbox
        # does not have and does not need, so an empty one is staged. The search is untouched.
        static = history.show(history.GROUP_B, f"{history.PATHS[history.GROUP_B]}/lab/static.py").decode()
        return {**files, "cell.py": CELL, "lab/__init__.py": "", "lab/static.py": static}
    return files


def sandboxed(name, data):
    """Run one named system in the official sandbox."""
    kind, _, rest = name.partition(":")
    if kind == "counts":
        return staging.run(data, rest or "adaptive")
    if kind == "astra":
        return history.run_astra(data, rest)
    if kind in ("floor", "cached", "cell"):
        return run_isolated(data, kind, [rest], stage(kind))
    return run_isolated(data, "genesis.investigators", [rest], stage("official"))


FULL = ("counts", "counts:adaptive_clash", "floor", *(f"official:{s}" for s in SYSTEMS),
        *(f"cached:{s}" for s in ("table", "table_conflict", "symbolic", "graph", "rhizome")),
        *(f"astra:{p}" for p in ("frontier", "prefix", "plan")), *(f"cell:{c}" for c in CELLS))


def resolved(packet, truth, output, stderr=b"", outcome="ok"):
    """Correct, resolved and wrong items by kind, judged by the official scorer and reference."""
    s = score(packet, truth, output, stderr, outcome)
    if not s["valid"]:
        raise ValueError(s["problem"])
    answer, reference = loads(output), truth["reference"]
    wrong = sum(v not in ("unresolved", reference["records"][r]) for r, v in answer["records"].items())
    wrong += sum(v["status"] not in ("unresolved", reference["claims"][c]["status"]) for c, v in answer["claims"].items())
    wrong += sum(v not in ("correct", "unresolved") for v in s["rule_recovery"]["verdicts"].values())
    parts = {"laws": ("rule_recovery", "accuracy"), "records": ("conflict_detection", "label_accuracy"),
             "claims": ("traceability", "claim_status_accuracy"), "traces": ("traceability", "exact")}
    out = {part: [s[a][b]["num"], s[a][b]["den"]] for part, (a, b) in parts.items()}
    return {**out, "wrong": wrong, "held_out": held_out(packet, truth, answer), **answer["work"]}


def held_out(packet, truth, answer):
    """Claims nobody queried that the published record labels prove: [proved, total]."""
    links = {c["id"]: c["derived_from"] for c in packet["claims"]}
    roots = {}

    def sources(ref):
        if ref not in links:
            return frozenset([ref])
        if ref not in roots:
            roots[ref] = frozenset().union(*map(sources, links[ref]))
        return roots[ref]

    asked, proved, total = set(packet["queries"]), 0, 0
    for cid in links:
        if cid not in asked:
            labels = {answer["records"][r] for r in sources(cid)}
            total += 1
            proved += "contradictory" in labels or labels == {"consistent"}
    return [proved, total]


def capped(packet, records):
    return validate_packet({**packet, "limits": {**packet["limits"], "inference": records}})


def direct(name):
    """An in-process solve function for a named system."""
    kind, _, rest = name.partition(":")
    if kind == "counts":
        return lambda packet: solve(packet, rest or "adaptive")
    if kind == "astra":
        return lambda packet: history.astra().solve(packet, rest)
    if kind == "cell":
        return lambda packet: history.group_b("static").solve(packet, *rest.split("/"))
    from genesis.investigators.__main__ import SYSTEMS as OFFICIAL

    return OFFICIAL[rest]


def switch_on_caches():
    """Every cache the historical systems could have had, in this process."""
    from genesis.investigators import common, graph_core, symbolic, table, table_conflict

    fast = {n: lru_cache(maxsize=None)(getattr(common, n)) for n in ("prefixes", "signature")}
    for module in (common, graph_core, symbolic, table, table_conflict):
        for name, function in fast.items():
            if hasattr(module, name):
                setattr(module, name, function)


# -- parts ------------------------------------------------------------------------------------


def full(seeds):
    """Cold processes in the official sandbox, one at a time, systems in rotating order."""
    worlds = [(s, *generate(f"dev:{s}", make_config("baseline"))) for s in seeds]
    rows = {}
    for repeat in range(REPEATS):
        for i, (seed, packet, truth) in enumerate(worlds):
            data, turn = dumps(packet), (i + repeat) % len(FULL)
            for name in FULL[turn:] + FULL[:turn]:
                result = sandboxed(name, data)
                row = rows.setdefault((seed, name), {"seed": seed, "system": name, "cpu_ms": [], "max_rss_kib": []})
                row["cpu_ms"].append(result["cpu_ms"])
                row["max_rss_kib"].append(result["max_rss_kib"])
                if not repeat:
                    row.update(resolved(packet, truth, result["stdout"], result["stderr"], result["outcome"]))
    return list(rows.values())


PROBE = """import runpy, sys
folder, module, *sys.argv[1:] = sys.argv[1:]
sys.path.insert(0, folder)
try:
    runpy.run_module(module, run_name="__main__", alter_sys=True)
finally:
    with open("/proc/self/status") as f:
        print(next(line for line in f if line.startswith("VmHWM")).split()[1], file=sys.stderr)
"""


def footprint_case(task):
    """Peak resident KiB of the system's own process image, read from inside it.

    The sandbox reports ru_maxrss, which a child inherits from the launcher that forked it,
    so it cannot show anything below the launcher's own size. VmHWM starts afresh at exec.
    """
    name, seed = task
    kind, _, rest = name.partition(":")
    files, module = {
        "counts": lambda: (staging.files(), "challenger"),
        "astra": lambda: ({**stage("floor"), "solver.py": history.show(
            history.ASTRA, "research/astra/solver.py").decode()}, "solver"),
        "official": lambda: (stage("official"), "genesis.investigators"),
    }.get(kind, lambda: (stage(kind), kind))()
    packet, _ = generate(f"dev:{seed}", make_config("baseline"))
    with tempfile.TemporaryDirectory() as folder:
        for path, text in files.items():
            target = Path(folder) / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8")
        done = subprocess.run(
            [sys.executable, "-I", "-B", "-c", PROBE, folder, module, rest or "adaptive"],
            input=dumps(packet), capture_output=True, check=True)
    return {"system": name, "seed": seed, "hwm_kib": int(done.stderr.split()[-1]),
            "answer_bytes": len(done.stdout)}


def footprint(seeds):
    with ProcessPoolExecutor() as pool:
        return list(pool.map(footprint_case, [(n, s) for s in seeds[:10] for n in FULL]))


WARM = ("counts", "counts:adaptive_clash", "counts@25", "astra:frontier", "astra:frontier@25", "astra:prefix@25",
        "official:table", "official:table_conflict", "official:symbolic", "official:graph", "official:rhizome",
        *(f"cell:{c}" for c in CELLS))


def warm_case(name, seeds):
    """CPU milliseconds per world once every index and cache the system builds is in place."""
    switch_on_caches()
    system, _, cap = name.partition("@")
    run, packets = direct(system), []
    for s in seeds:
        packet, _ = generate(f"dev:{s}", make_config("baseline"))
        packets.append(capped(packet, len(packet["records"]) * int(cap) // 100) if cap else packet)
    for packet in packets:
        run(packet)
    out = []
    for packet in packets:
        spent = []
        for _ in range(3):
            start = time.process_time()
            run(packet)
            spent.append(1000 * (time.process_time() - start))
        out.append(statistics.median(spent))
    return out


def warm(seeds):
    return {name: dict(zip(map(str, seeds), in_fork(warm_case, name, seeds))) for name in WARM}


def _indexed_case(name, seeds):
    """warm_case, with Group A's compiled rule index kept between solves. Its code is unchanged."""
    module = history.astra()
    build = lru_cache(maxsize=None)(module.Index)
    module.Index = lambda arity, families: build(arity, tuple(families))
    return warm_case(name, seeds)


def warm_indexed(seeds):
    """Added after the evaluation, in Group A's favour. See DEVIATIONS.md.

    Group A's solver compiles its index again in every call, so in `warm` it never was warm.
    """
    names = ("counts", "counts@25", *(f"astra:{p}{cap}" for p in ("frontier", "prefix") for cap in ("", "@25")))
    return {name: dict(zip(map(str, seeds), in_fork(_indexed_case, name, seeds))) for name in names}


def clash(seeds):
    """Warm full solves with and without the conflict bound, alternating in one process."""
    rows = []
    for s in seeds:
        packet, _ = generate(f"dev:{s}", make_config("baseline"))
        spent = {"adaptive": [], "adaptive_clash": []}
        for i in range(41):
            for arm in sorted(spent, reverse=i % 2):
                start = time.process_time()
                solve(packet, arm)
                spent[arm].append(1000 * (time.process_time() - start))
        rows.append({"seed": s, **{arm: statistics.median(v[1:]) for arm, v in spent.items()}})
    return rows


BUDGET = (*(f"counts:{a}" for a in ARMS), *(f"astra:{p}" for p in ASTRA),
          *(f"official:{s}" for s in ("table", "symbolic", "graph", "rhizome")))


def budget_case(task):
    seed, profile = task
    packet, truth = generate(f"dev:{seed}", make_config(profile))
    rows = []
    for cap in CAPS:
        trial = capped(packet, len(packet["records"]) * cap // 100)
        for name in BUDGET:
            start = time.process_time()
            answer = direct(name)(trial)
            spent = 1000 * (time.process_time() - start)
            rows.append({"seed": seed, "profile": profile, "cap": cap, "system": name, "cpu_ms": spent,
                         **resolved(trial, truth, dumps(answer))})
    return rows


def budget(seeds):
    with ProcessPoolExecutor() as pool:
        return [r for rows in pool.map(budget_case, [(s, p) for s in seeds for p in STRESS]) for r in rows]


def settle_case(task):
    """Records the adaptive arm reads before every query is settled, and what choosing them costs."""
    seed, profile = task
    packet, truth = generate(f"dev:{seed}", make_config(profile))
    solve(packet), solve(packet, "adaptive", settle=True)  # warm
    row = {"seed": seed, "profile": profile, "records": len(packet["records"])}
    for name, run in (("all", lambda: solve(packet)), ("settle", lambda: solve(packet, "adaptive", settle=True))):
        spent = []
        for _ in range(3):
            start = time.process_time()
            answer = run()
            spent.append(1000 * (time.process_time() - start))
        got = resolved(packet, truth, dumps(answer))
        row[name] = {"cpu_ms": statistics.median(spent), "reads": got["inference"], "claims": got["claims"],
                     "laws": got["laws"], "wrong": got["wrong"]}
    return row


def settle(seeds):
    with ProcessPoolExecutor(2) as pool:
        return list(pool.map(settle_case, [(s, p) for s in seeds for p in STRESS]))


def allowance_case(seed):
    """Small shares of the official allowance, with our records priced the way `table` pays.

    There a record costs one unit for every partial rule it is checked against, so a record
    costs us as many units as the hypothesis space has lanes.
    """
    packet, truth = generate(f"dev:{seed}", make_config("baseline"))
    lanes = {a: len(space_for(a).lanes.unpack(bytes(space_for(a).lanes.size))) for a in (1, 2)}
    price = {law["id"]: lanes[law["arity"]] for law in packet["laws"]}
    rows = []
    for share in (1, 2, 5):
        units = packet["limits"]["inference"] * share // 100
        for name in (*(f"official:{s}" for s in SYSTEMS), *(f"cell:{c}" for c in CELLS)):
            trial = capped(packet, units)
            rows.append({"seed": seed, "share": share, "system": name,
                         **resolved(trial, truth, dumps(direct(name)(trial)))})
        for arm in ("adaptive", "static"):
            trial = capped(packet, units // max(price.values()))
            rows.append({"seed": seed, "share": share, "system": f"counts:{arm}", "units": units,
                         **resolved(trial, truth, dumps(solve(trial, arm)))})
    return rows


def allowance(seeds):
    with ProcessPoolExecutor() as pool:
        return [r for rows in pool.map(allowance_case, seeds) for r in rows]


def law_streams(seed, rho):
    """Group B's own stream for every law of a world."""
    packet, _ = generate(f"dev:{seed}", make_config("baseline"))
    for law in packet["laws"]:
        records = sorted((r for r in packet["records"] if r["law"] == law["id"]), key=lambda r: r["id"])
        yield law["arity"], history.group_b("events").make_stream(f"{seed}|{law['id']}", records, rho)


def stream_case(seed):
    """CPU milliseconds for the whole world, systems interleaved within one process."""
    rows = []
    for rho in RHOS:
        streams = list(law_streams(seed, rho))
        count = sum(len(events) for _, events in streams)
        for name in STREAMS:
            for mode in ("quiet", "reports", "audit"):
                spent = []
                for _ in range(1 if mode == "audit" else 3):
                    total = 0.0
                    for arity, events in streams:
                        system = stream_system(name)(arity)
                        start = time.process_time()
                        for kind, r in events:
                            system.apply(kind, r)
                            if mode == "reports":
                                system.report()
                        if mode == "audit":
                            start = time.process_time()
                            system.audit()
                        total += time.process_time() - start
                    spent.append(1000 * total)
                rows.append({"seed": seed, "rho": rho, "system": name, "mode": mode, "events": count,
                             "cpu_ms": statistics.median(spent)})
    return rows


def stream(seeds):
    with ProcessPoolExecutor(3) as pool:
        return [r for rows in pool.map(stream_case, seeds) for r in rows]


def exact_case(task):
    """Our reports against the official oracle after every event: [disagreements, reports]."""
    from genesis.contract.families import signature
    from genesis.oracle.version_space import label, version_space

    seed, rho = task
    wrong = reports = 0
    for arity, events in law_streams(seed, rho):
        system, live = stream_system("counts")(arity), {}
        for kind, r in events:
            live.update({r["id"]: r}) if kind == "add" else live.pop(r["id"])
            system.apply(kind, r)
            rules = version_space(arity, list(live.values()))
            one = len({signature(*rule) for rule in rules}) == 1
            wrong += system.report() != {
                "status": "determined" if one else "underdetermined", "rules": rules,
                "labels": {rid: label([rid in missed for missed in rules.values()]) for rid in live}}
            reports += 1
    return {"seed": seed, "rho": rho, "disagreements": wrong, "reports": reports}


def exact(seeds):
    with ProcessPoolExecutor() as pool:
        return list(pool.map(exact_case, [(s, rho) for s in seeds for rho in RHOS]))


def memory_case(name, seed):
    """Traced KiB held after the streams of one world, all eight laws alive, indexes included."""
    streams = list(law_streams(seed, 10))
    make = stream_system(name)
    gc.collect()
    tracemalloc.start()
    held = []
    for arity, events in streams:
        held.append(make(arity))
        for kind, r in events:
            held[-1].apply(kind, r)
    gc.collect()
    now, peak = tracemalloc.get_traced_memory()
    return [now / 1024, peak / 1024]


def _memory_task(task):
    return in_fork(memory_case, *task)


def memory(seeds):
    tasks = [(name, s) for s in seeds for name in STREAMS]
    with ProcessPoolExecutor() as pool:
        return [{"system": n, "seed": s, "held_kib": held, "peak_kib": peak}
                for (n, s), (held, peak) in zip(tasks, pool.map(_memory_task, tasks))]


PARTS = {f.__name__: f for f in (full, footprint, warm, warm_indexed, clash, budget, settle, allowance, stream, exact, memory)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("part", choices=PARTS)
    parser.add_argument("--seeds", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    with open(args.seeds, encoding="utf-8") as f:
        plan = json.load(f)
    os.environ["CHALLENGER_SALT"] = plan["commit"]
    data = PARTS[args.part](plan["seeds"])
    with open(Path(args.out) / f"{args.part}.json", "w", encoding="utf-8") as f:
        json.dump(data, f, separators=(",", ":"))
        f.write("\n")


if __name__ == "__main__":
    main()
