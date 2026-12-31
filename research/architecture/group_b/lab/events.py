"""Turns the records of one law into a stream of arrivals and retractions."""

from genesis.generator.drbg import DRBG


def make_stream(seed, records, rho):
    """[("add" | "retract", record), ...]. rho is a percentage; a retracted record never returns."""
    rng = DRBG(f"group-b-stream|{seed}|{rho}")
    events, live = [], []
    for n, r in enumerate(rng.shuffled(records), 1):
        events.append(("add", r))
        live.append(r)
        if n > 3 and rng.below(100) < rho:
            gone = live.pop(rng.below(len(live)))
            events.append(("retract", gone))
    return events
