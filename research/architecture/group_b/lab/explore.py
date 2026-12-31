"""Exploratory, written after the evaluation results were seen: python -m lab.explore DIR

1. Picks the best candidate and the best rival of study A by CPU time instead of by units.
2. Times the published table and graph against the same algorithms with the list of partial
   rules cached, to see where the difference between the two rankings comes from.
"""

import json
import sys
import time
from pathlib import Path

from genesis.generator.world import generate
from genesis.investigators import graph, table

from . import static
from .analyze import ratio


def by_cpu(directory):
    worlds = json.loads((directory / "cpu.json").read_text())["worlds"]
    ms = {n[2:]: [w["ms"][n] for w in worlds] for n in worlds[0]["ms"] if n.startswith("a|")}
    best = min((n for n in ms if "/constraint" in n), key=lambda n: sum(ms[n]))
    rival = min((n for n in ms if "/constraint" not in n), key=lambda n: sum(ms[n]))
    chosen = "early/id/constraint+spread"
    return {
        "best candidate by cpu": best,
        "best rival by cpu": rival,
        "best / rival": ratio(ms[best], ms[rival]),
        "the registered candidate / that rival": ratio(ms[chosen], ms[rival]),
        "constraint / flat, same core and row order": {
            f"{core}{extra}": ratio(ms[f"{core}/id/constraint{extra}"], ms[f"{core}/id/flat{extra}"]) for core in static.CORES for extra in ("", "+spread")
        },
    }


def caching(directory, worlds=10):
    seeds = [w["seed"] for w in json.loads((directory / "cpu.json").read_text())["worlds"]][:worlds]
    jobs = {
        "table, published": table.solve,
        "table, cached": lambda p: static.solve(p, "table", "id", "flat"),
        "graph, published": graph.solve,
        "graph, cached": lambda p: static.solve(p, "graph", "id", "flat"),
    }
    total = dict.fromkeys(jobs, 0.0)
    for seed in seeds:
        packet, _ = generate(f"dev:{seed}")
        best = dict.fromkeys(jobs, 1e9)
        for _ in range(5):
            for name, job in jobs.items():
                start = time.process_time()
                job(packet)
                best[name] = min(best[name], time.process_time() - start)
        for name in jobs:
            total[name] += best[name]
    return {name: round(t * 1000, 1) for name, t in total.items()}


if __name__ == "__main__":
    where = Path(sys.argv[1])
    found = {"study a judged by cpu": by_cpu(where), "cpu ms over the first 10 worlds": caching(where)}
    (where / "exploratory.json").write_text(json.dumps(found, indent=1) + "\n")
    print(json.dumps(found, indent=1))
