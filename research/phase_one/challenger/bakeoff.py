"""The preregistered choice between three kernels, on calibration seeds only.

    python3 -m challenger.bakeoff          (from research/phase_one)

Each measurement runs in a fresh fork, so every kernel builds its own indexes from nothing.
The interpreter and the imports are outside the measured interval for all three.
"""

import json
import os
import statistics
import sys
import time
import traceback
import tracemalloc
from concurrent.futures import ProcessPoolExecutor

from . import harness
from .events import events
from .kernels.consensus import Consensus
from .kernels.counts import Counts
from .kernels.sql import Sql, _database

from genesis.contract.packet import MAX_FAULTS
from genesis.generator.world import generate
from genesis.private.config import make_config

KERNELS = {"counts": Counts, "consensus": Consensus, "sql": Sql}
SEEDS = range(3001, 3011)
REPEATS = 3


def in_fork(work, *args):
    """Run work(*args) in a child process and return its JSON result."""
    read, write = os.pipe()
    pid = os.fork()
    if not pid:
        try:
            os.write(write, json.dumps(work(*args)).encode())
        except BaseException:
            traceback.print_exc()
        finally:
            os._exit(0)
    os.close(write)
    with os.fdopen(read, "rb") as pipe:
        data = pipe.read()
    os.waitpid(pid, 0)
    if not data:
        raise RuntimeError(f"{work.__name__}{args[:1]} failed")
    return json.loads(data)


def laws_of(packet):
    by_law = {law["id"]: [] for law in packet["laws"]}
    for r in packet["records"]:
        by_law[r["law"]].append(r)
    return [(law["arity"], by_law[law["id"]]) for law in packet["laws"]]


def solve(name, packet):
    out = []
    for arity, records in laws_of(packet):
        kernel = KERNELS[name](arity, packet["task"]["families"])
        for r in records:
            kernel.add(r)
        status, _, labels = kernel.report(MAX_FAULTS)
        out.append([status, labels])
    return out


def solve_cpu(name, packet):
    start = time.process_time()
    solve(name, packet)
    return time.process_time() - start


def solve_memory(name, packet):
    """Peak bytes: Python's traced allocations plus SQLite's own pages, which are not traced."""
    tracemalloc.start()
    solve(name, packet)
    peak = tracemalloc.get_traced_memory()[1]
    if name == "sql":
        for arity in {law["arity"] for law in packet["laws"]}:
            link = _database(arity, tuple(sorted(packet["task"]["families"]))).link
            pages, size = (link.execute(f"PRAGMA {p}").fetchone()[0] for p in ("page_count", "page_size"))
            peak += pages * size
    return peak


def stream_cpu(name, packet, seed):
    """CPU per event when every event is followed by a full report of its law."""
    solve(name, packet)  # warm: the stream is the long-running setting
    count, start = 0, time.process_time()
    for arity, records in laws_of(packet):
        kernel = KERNELS[name](arity, packet["task"]["families"])
        for kind, r in events(records, 0.1, f"{seed}|{r_law(records)}"):
            getattr(kernel, kind)(r)
            kernel.report(MAX_FAULTS)
            count += 1
    return (time.process_time() - start) / count


def r_law(records):
    return records[0]["law"]


def gate(name, packet, truth, seed):
    """Count label errors against the official reference, for the solve and for the stream."""
    from genesis.oracle.version_space import analyse_law, label

    reference = truth["reference"]
    errors = checked = 0
    for law, (status, labels) in zip(packet["laws"], solve(name, packet)):
        errors += status != reference["laws"][law["id"]]["status"]
        checked += 1 + len(labels)
        errors += sum(reference["records"][rid] != v for rid, v in labels.items())
    for arity, records in laws_of(packet):
        kernel = KERNELS[name](arity, packet["task"]["families"])
        live = {}
        for kind, r in events(records, 0.1, f"{seed}|{r_law(records)}"):
            getattr(kernel, kind)(r)
            live[r["id"]] = r
            if kind == "retract":
                del live[r["id"]]
            if not live:
                continue
            space, law = analyse_law(arity, list(live.values()), packet["task"]["families"])
            status, _, labels = kernel.report(MAX_FAULTS)
            want = {rid: label([rid in missed for missed in space.values()]) for rid in live}
            errors += (status != law["status"]) + sum(want[i] != labels[i] for i in want)
            checked += 1 + len(want)
    return [errors, checked]


def gate_case(task):
    name, seed = task
    packet, truth = generate(f"dev:{seed}", make_config("baseline"))
    return gate(name, packet, truth, seed)


def main(path):
    rows = []
    # The gate is not timed, so it may use every core. The timings then run one at a time.
    tasks = [(name, seed) for seed in SEEDS for name in KERNELS]
    with ProcessPoolExecutor() as pool:
        gates = dict(zip(tasks, pool.map(gate_case, tasks)))
    print("gate done", file=sys.stderr, flush=True)
    for seed in SEEDS:
        packet, _ = generate(f"dev:{seed}", make_config("baseline"))
        for name in KERNELS:
            errors, checked = gates[name, seed]
            rows.append({
                "seed": seed, "kernel": name, "errors": errors, "checked": checked,
                "solve_ms": 1000 * statistics.median(in_fork(solve_cpu, name, packet) for _ in range(REPEATS)),
                "event_ms": 1000 * statistics.median(in_fork(stream_cpu, name, packet, seed) for _ in range(REPEATS)),
                "peak_kib": in_fork(solve_memory, name, packet) / 1024,
            })
            print(rows[-1], file=sys.stderr, flush=True)
    summary = {}
    for name in KERNELS:
        mine = [r for r in rows if r["kernel"] == name]
        summary[name] = {
            "errors": sum(r["errors"] for r in mine), "checked": sum(r["checked"] for r in mine),
            **{m: statistics.median(r[m] for r in mine) for m in ("solve_ms", "event_ms", "peak_kib")},
        }
    for m in ("solve_ms", "event_ms", "peak_kib"):
        best = min(s[m] for s in summary.values())
        for s in summary.values():
            s.setdefault("ratios", {})[m] = s[m] / best
    for s in summary.values():
        s["score"] = statistics.geometric_mean(s["ratios"].values())
    with open(path, "w", encoding="utf-8") as out:
        json.dump({"summary": summary, "rows": rows}, out, indent=1)
        out.write("\n")
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main(harness.HERE / "results" / "bakeoff.json")
