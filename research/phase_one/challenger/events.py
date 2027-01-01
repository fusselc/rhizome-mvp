"""Evidence streams: every record arrives once, and some are withdrawn again."""

import random


def events(records, rate, seed):
    """Yield ("add" | "retract", record). After each arrival, withdraw one with probability rate."""
    rng = random.Random(f"challenger|{seed}")
    waiting = sorted(records, key=lambda r: r["id"])
    rng.shuffle(waiting)
    live = []
    for r in waiting:
        live.append(r)
        yield "add", r
        if rng.random() < rate:
            yield "retract", live.pop(rng.randrange(len(live)))
