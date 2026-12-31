"""Reproduces the published totals for dev seeds 1 to 10 before anything else counts."""

import json
from concurrent.futures import ProcessPoolExecutor

from . import GENESIS
from .study import study_a


def main():
    with ProcessPoolExecutor(4) as pool:
        worlds = list(pool.map(study_a, range(1, 11)))
    published = json.loads((GENESIS / "reports" / "difficulty.json").read_text())["results"]
    names = {"rules": "rules", "f1": "conflict F1", "records": "record labels", "tracing": "exact tracing", "claims": "claim labels"}
    wrong = checked = 0
    for allowance, profile in ((100, "baseline"), (5, "inference-5"), (2, "inference-2"), (1, "inference-1")):
        for system, want in published[profile]["systems"].items():
            cells = [w["cells"][f"{allowance}|published:{system}"] for w in worlds]
            pairs = [([sum(c[k][i] for c in cells) for i in (0, 1)], [want[v]["num"], want[v]["den"]]) for k, v in names.items()]
            pairs += [(sum(c[k] for c in cells), want["work"][k]["used"]) for k in ("inference", "traversal")]
            checked += len(pairs)
            for got, expected in pairs:
                if got != expected:
                    wrong += 1
                    print(f"{profile} {system}: got {got}, published {expected}")
    print(f"{checked - wrong} of {checked} published totals reproduced")
    return bool(wrong)


if __name__ == "__main__":
    raise SystemExit(main())
