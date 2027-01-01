"""Audit paired development records and regenerate descriptive tables offline."""

import argparse
import json
from collections import defaultdict
from fractions import Fraction
from pathlib import Path
from random import Random
from statistics import mean, median, quantiles

from .study import CELLS, CONTEXT, MATCHED, SEEDS, STOCK, STRESS

ROUNDS = ("add", "correct", "withdraw", "reinstate", "withdraw_copy")
RIVALS = ("prefix", "greedy", "greedy_b")
C_PAIRS = tuple(zip(CELLS[1::2], CELLS[::2]))
ALL = MATCHED + CONTEXT
STREAM = CELLS + ("view",)


def _read(path, fields):
    data = {}
    with path.open(encoding="utf-8") as file:
        for line in file:
            row = json.loads(line)
            key = tuple(row[k] for k in fields)
            if key in data:
                raise ValueError(f"duplicate key {key} in {path}")
            data[key] = row
    return data


def _join(directory, scores, timings, fields, shared):
    """Pair by ID even when worker output order differs. Keep scores authoritative."""
    ids = fields + ("policy",)
    rows = _read(directory / scores, ids)
    costs = _read(directory / timings, ids)
    if rows.keys() != costs.keys():
        raise ValueError(f"unpaired measurements in {timings}")
    cases = defaultdict(dict)
    for key in sorted(rows):
        row, cost = rows[key], costs[key]
        if set(row).intersection(cost) != set(ids):
            raise ValueError(f"measurements overwrite scores for {key}")
        cases[key[:-1]][key[-1]] = row | cost
    for key, group in cases.items():
        if len({tuple(r[k] for k in shared) for r in group.values()}) != 1:
            raise ValueError(f"unmatched inputs or denominators at {key}")
    return cases


def load(directory, seeds):
    if not seeds or len(set(seeds)) != len(seeds):
        raise ValueError("expected distinct seeds")
    common = ("n", "limit_inference", "limit_traversal")
    static = _join(directory, "records.jsonl", "measurements.jsonl", ("seed", "profile", "cap"),
                   common + ("packet_hash", "nlaws", "ndetermined", "nrecords", "positives"))
    stock = {(s, p, 0): ALL for s in seeds for p in STOCK}
    stress = {(s, p, c): MATCHED for s in seeds for p in STRESS for c in (25, 50, 75)}
    if {k: set(v) for k, v in static.items()} != {k: set(v) for k, v in (stock | stress).items()}:
        raise ValueError("incomplete or unexpected static grid")

    stream = _join(directory, "stream.jsonl", "stream_measurements.jsonl", ("seed", "cap", "step"),
                   common + ("kind", "steps", "trial_hash", "eligible", "suspended", "inconsistent"))
    if {(s, c) for s, c, _ in stream} != {(s, c) for s in seeds for c in (25, 100)}:
        raise ValueError("incomplete or unexpected stream grid")
    for seed in seeds:
        steps = {step for s, _, step in stream if s == seed}
        if len(steps) <= 1 or (len(steps) - 1) % len(ROUNDS) or steps != set(range(len(steps))):
            raise ValueError(f"incomplete edit cycle for seed {seed}")
        for step in steps:
            kind = ROUNDS[(step - 1) % len(ROUNDS)] if step else "initial"
            for cap in (25, 100):
                group = stream.get((seed, cap, step), {})
                if (set(group) != set(STREAM) or group["000"]["kind"] != kind
                        or group["000"]["steps"] != len(steps)):
                    raise ValueError(f"unpaired stream step {seed}, {cap}, {step}")
    return static, stream


def total(rows, key):
    return sum(r[key] for r in rows)


def coverage(rows, key="q", denominator="n"):
    """Equal weight per packet with a defined rate."""
    values = [Fraction(r[key], r[denominator]) for r in rows if r[denominator]]
    return f"{100 * float(mean(values)):.2f}" if values else ""


def pooled(numerator, denominator):
    return f"{100 * numerator / denominator:.2f}" if denominator else ""


def _interval(clusters):
    """Resample paired seed totals and their denominators together."""
    rng = Random(1)
    values = []
    for _ in range(2000):
        draw = rng.choices(clusters, k=len(clusters))
        numerator, denominator = zip(*draw)
        if not sum(denominator):
            return ""
        values.append(100 * sum(numerator) / sum(denominator))
    cuts = quantiles(values, n=40, method="inclusive")
    return f"[{cuts[0]:+.2f}, {cuts[-1]:+.2f}]"


def _wtl(values):
    wins = sum(v > 0 for v in values)
    ties = sum(v == 0 for v in values)
    return f"{wins}/{ties}/{len(values) - wins - ties}"


def compare(cases, left, right, metric="q", interaction=False):
    """Compute a coverage difference or pooled resource reduction. Positive favors left."""
    clusters = defaultdict(lambda: [0, 0])
    deltas = []
    for case in cases:
        a, b = case[left], case[right]
        if metric in ("q", "laws"):
            difference = a[metric] - b[metric]
            if interaction:
                difference -= case["010"][metric] - case["000"][metric]
            delta = Fraction(difference, a["n" if metric == "q" else "nlaws"])
            weight = 1
        else:
            delta, weight = b[metric] - a[metric], b[metric]
        deltas.append(delta)
        clusters[a["seed"]][0] += delta
        clusters[a["seed"]][1] += weight
    net, denominators = zip(*clusters.values())
    effect = Fraction(sum(net), sum(denominators)) if sum(denominators) else None
    interval = _interval([(float(x), y) for x, y in clusters.values()])
    displayed = f"{100 * float(effect):+.2f}" if effect is not None else ""
    return effect, sum(x > 0 for x in net), (displayed, interval, _wtl(deltas), _wtl(net))


def table(headings, rows):
    def line(fields):
        return "| " + " | ".join(map(str, fields)) + " |"
    return "\n".join([line(headings), line(["---"] * len(headings)), *(line(r) for r in rows)])


def accuracy(rows):
    tp, flagged, positives = (total(rows, k) for k in ("tp", "flagged", "positives"))
    return (coverage(rows), coverage(rows, "exact"), coverage(rows, "laws", "nlaws"),
            coverage(rows, "determined", "ndetermined"), coverage(rows, "records", "nrecords"),
            pooled(tp, flagged), pooled(tp, positives), pooled(2 * tp, flagged + positives),
            total(rows, "unresolved"), total(rows, "wrong"), total(rows, "invalid"))


def timing(rows, cold):
    fields = ["cpu_ns", "wall_ns", "setup_ns", "preprocess_ns"]
    if cold:
        fields.append("solve_ns")
    medians = [f"{median(r[k] for r in rows) / 1e6:.3f}" for k in fields]
    rss = median(r["rss_kib"] for r in rows)
    return (*medians, f"{rss:.0f}")


def static_tables(static, stress):
    panels = {"stress": stress}
    for profile in STOCK:
        panels[profile] = [v for (_, p, c), v in static.items() if p == profile and not c]
    scores, costs = [], []
    for label, panel in panels.items():
        for policy in (MATCHED if label == "stress" else ALL):
            rows = [case[policy] for case in panel]
            scores.append((label, policy, *accuracy(rows)))
            work = [f"{mean(r[k] for r in rows):.1f}" for k in ("inference", "traversal", "predictions")]
            times = timing(rows, True)
            if policy in CONTEXT:
                work[-1] = ""
                times = (*times[:2], "", "", *times[4:])
            costs.append((label, policy, *work, *times))

    yield "## Static coverage"
    yield ("Percentages average packet fractions. Query credit requires an exact trace and correct status. "
           "Determined uses only determined laws. Contradiction precision, recall and F1 pool counts. "
           "Abstentions count queries. Wrong counts definitive errors across all item types. "
           "Empty cells denote undefined rates.")
    yield table(("Panel", "Policy", "Query %", "Trace %", "Law %", "Determined %", "Record %",
                 "P %", "R %", "F1 %", "Abstentions", "Wrong", "Invalid"), scores)
    yield "### Query coverage by profile and pass fraction (%)"
    yield table(("Profile", "Cap", *MATCHED), (
        (profile, cap, *(coverage([v[policy] for (_, p, c), v in static.items()
                                    if p == profile and c == cap]) for policy in MATCHED))
        for profile in STRESS for cap in (25, 50, 75)))
    yield "### Cold observations"
    yield ("Inference and traversal are mean reported units. Predictions count setup evaluations. "
           "CPU, wall, index setup, per-packet preprocessing, solve and peak RSS show medians. "
           "Times are in ms. Solve includes both preparation stages. For table_conflict and symbolic, "
           "setup, predictions and preprocessing are uninstrumented and shown blank.")
    yield table(("Panel", "Policy", "Inference", "Traversal", "Predictions", "CPU", "Wall",
                 "Setup", "Preprocess", "Solve", "RSS KiB"), costs)


def stream_tables(stream):
    yield "## Evolving evidence"
    yield ("Coverage averages snapshot fractions with all queries in the denominator, including "
           "suspensions. Eligible excludes queries with missing sources or infeasible laws. "
           "Missing counts unanswered eligible items across all types. Wrong includes stale verdicts "
           "and withdrawal errors. Restored counts function alternatives that reentered C's outer set. "
           "Work, CPU seconds and event counts are totals.")
    scores, costs = [], []
    for cap in (100, 25):
        for updates in (False, True):
            label = "updates" if updates else "initial"
            for policy in STREAM:
                rows = [v[policy] for (_, c, step), v in stream.items() if c == cap and bool(step) == updates]
                scores.append((cap, label, policy, coverage(rows), coverage(rows, "q", "eligible"),
                               *(total(rows, key) for key in ("missing", "wrong", "withdrawn")),
                               total(rows, "restored") if policy.endswith("1") else "",
                               total(rows, "inference"), total(rows, "traversal"),
                               f"{total(rows, 'cpu_ns') / 1e9:.4f}"))
                costs.append((cap, label, policy, *timing(rows, False)))
    yield table(("Cap", "Phase", "Policy", "Query %", "Eligible %", "Missing", "Wrong", "Withdrawn", "Restored",
                 "Inference", "Traversal", "CPU s"), scores)
    yield "### Query coverage on edits (%)"
    yield ("Infeasible counts laws and suspended counts queries per event, summed once per cap. "
           "Reinstating a root restores its identity. Removing the copy restores the original evidence.")
    events = []
    for cap in (100, 25):
        for kind in ROUNDS:
            panel = [v for (_, c, _), v in stream.items() if c == cap and v["000"]["kind"] == kind]
            refs = [v["000"] for v in panel]
            events.append((cap, kind, len(panel), total(refs, "inconsistent"), total(refs, "suspended"),
                           *(coverage([v[p] for v in panel]) for p in STREAM)))
    yield table(("Cap", "Edit", "Events", "Infeasible", "Suspended", *STREAM), events)
    yield "### Stream measurements"
    yield ("Medians per snapshot in ms. Each worker reuses the domain index across its own updates. "
           "RSS is the process peak so far, including initialization.")
    yield table(("Cap", "Phase", "Policy", "CPU", "Wall", "Setup", "Preprocess", "RSS KiB"), costs)


def complete(r):
    return (r["q"] == r["n"] == r["exact"] and r["laws"] == r["nlaws"]
            and r["records"] == r["nrecords"] and not r["invalid"] and not r["wrong"])


def validity(static, stream, seeds):
    rows = [r for case in static.values() for r in case.values()]
    edits = [r for case in stream.values() for r in case.values()]
    replay = [r for r in rows if r["seed"] == seeds[0] and r["profile"] == "baseline" and r["cap"] in (0, 50)]
    checks = {
        "Static definitive errors": total(rows, "wrong"),
        "Invalid static answers": total(rows, "invalid"),
        "Work overruns": sum(not 0 <= r[k] <= r["limit_" + k]
                             for r in rows + edits for k in ("inference", "traversal")),
        "Incomplete baseline answers": sum(not complete(r) for r in rows
                                           if not r["cap"] and r["profile"] == "baseline"),
        "Non-silent zero-work answers": sum(any(r[k] for k in ("q", "exact", "laws", "records"))
                                           for r in rows if r["profile"] == "nothing"),
        "Stream errors": total(edits, "wrong"),
        "Eligible items missed at full stream budget": total([r for r in edits if r["cap"] == 100], "missing"),
        "Missing static replays in the check sample": len(replay) - total(replay, "replayed"),
    }
    return checks, len(replay)


def cold_ratios(baseline):
    results = []
    for key in ("cpu_ns", "rss_kib"):
        medians = {p: median(v[p][key] for v in baseline) for p in ("000", *RIVALS, *CONTEXT, "111")
                   if all(complete(v[p]) for v in baseline)}
        candidates = [p for p in medians if p != "111"]
        if not candidates or "111" not in medians:
            results.append(("", None))
            continue
        best = min(candidates, key=medians.get)
        ratio = medians["111"] / medians[best] if medians[best] else None
        results.append((best, ratio))
    return results


def report(directory, seeds=SEEDS):
    static, stream = load(directory, seeds)
    stress = [v for (_, _, cap), v in static.items() if cap]
    maximum = [v for (_, p, cap), v in static.items() if cap and p == "faults-max"]
    baseline = [v for (_, p, cap), v in static.items() if not cap and p == "baseline"]
    full = [v for (_, c, step), v in stream.items() if c == 100 and step]
    tight = [v for (_, c, step), v in stream.items() if c == 25 and step]
    checks, replays = validity(static, stream, seeds)
    effects = []

    def contrast(panel, name, left, right, metric="q", interaction=False):
        effect, wins, cells = compare(panel, left, right, metric, interaction)
        label = "A×B" if interaction else f"{left} − {right}"
        units = {"q": "Query pp", "laws": "Law pp", "cpu_ns": "CPU saved %", "inference": "Checks saved %"}
        effects.append((name, label, units[metric], *cells))
        return effect, wins

    a = {p: contrast(stress, "Stress", "100", p)[0] for p in ("000", "prefix", "greedy")}
    laws = contrast(stress, "Stress", "100", "000", "laws")[0]
    b = contrast(maximum, "Faults max", "110", "100")[0]
    contrast(stress, "Stress", "010", "000")
    contrast(stress, "Stress", "110", "100")
    ab = contrast(stress, "Stress", "110", "100", interaction=True)[0]
    c_changes = {}
    for on, off in C_PAIRS:
        c_changes[on] = sum(v[on]["answer_hash"] != v[off]["answer_hash"] for v in static.values())
        contrast(stress, "Stress", on, off)
    rivals = {p: contrast(stress, "Stress", "111", p) for p in RIVALS}
    strongest = max(MATCHED, key=lambda p: sum(Fraction(v[p]["laws"], v[p]["nlaws"]) for v in stress))
    law_gap = contrast(stress, "Stress", "111", strongest, "laws")[0]
    check_savings, query_gains = {}, {}
    for on, off in C_PAIRS:
        contrast(full, "Full edits", on, off)
        check_savings[on] = contrast(full, "Full edits", on, off, "inference")[0]
        query_gains[on] = contrast(tight, "25% edits", on, off)[0]
    contrast(tight, "25% edits", "111", "view")
    saved = check_savings["111"]
    cpu = contrast(full, "Full edits", "111", "view", "cpu_ns")[0]

    five, ten = Fraction(5, 100), Fraction(10, 100)
    hypotheses = {
        "H1 · A earns ≥5 query points over 000 and Prefix": min(a["000"], a["prefix"]) >= five,
        "H1 · A loses ≥5 law points to 000": laws <= -five,
        "H1 · Smaller query gain against Greedy than against Prefix": a["greedy"] < a["prefix"],
        "H2 · B adds ≥1 query point to A at faults-max": b >= Fraction(1, 100),
        "H2 · Negative A×B interaction": ab < 0,
        "H2 · No static answer changes with C": not any(c_changes.values()),
        "H3 · C saves ≥80% of full update checks over 110": saved is not None and saved >= Fraction(4, 5),
        "H3 · CPU savings over View below 10%": cpu is not None and cpu < ten,
        "H3 · C improves tight update coverage over 110": query_gains["111"] > 0,
    }
    gates = {"Validity checks": not any(checks.values())}
    for rival, (effect, wins) in rivals.items():
        gates[f"≥5 query points over {rival} and ≥8 winning seeds"] = effect >= five and wins >= 8
    gates[f"Within 5 law points of {strongest}"] = law_gap >= -five
    gates["≥10% full update CPU savings over View"] = cpu is not None and cpu >= ten
    for label, (best, ratio) in zip(("CPU", "peak RSS"), cold_ratios(baseline)):
        detail = f" ({ratio:.3f}× {best})" if ratio is not None else ""
        gates[f"Cold {label} ≤2× best conventional median{detail}"] = ratio is not None and ratio <= 2
    gates["Pursue 111 as a package"] = all(gates.values()) and tuple(seeds) == tuple(SEEDS)

    def decisions(title, tests):
        return table((title, "Met"), ((k, "Yes" if passed else "No") for k, passed in tests.items()))

    title = "Genesis 1B public development" if tuple(seeds) == tuple(SEEDS) else "Debug sample only"
    distinct = len({v["000"]["packet_hash"] for v in stress})
    return "\n\n".join([
        f"# {title}",
        f"{len(seeds)} seeds, {len(stress)} paired stress cases ({distinct} distinct packets), "
        f"{len(static) - len(stress)} stock cases and {len(full)} updates per cap. "
        "All performance comparisons are exploratory. Developer measurements and self-reported "
        "charges do not enforce equal computation.",
        decisions("Package screen", gates), decisions("Prediction", hypotheses),
        "## Paired effects",
        "Differences in percentage points use equal packet or snapshot weights. A×B is "
        "(110 − 100) − (010 − 000). Savings use one minus the ratio of pooled costs. "
        "Positive values favor the left policy. Wins, ties and losses count cases and seeds. "
        "Descriptive 95% percentile intervals resample paired seed clusters 2,000 times with random seed 1. "
        "Edits exclude initialization. Screen decisions use unrounded values.",
        table(("Panel", "Pair", "Measure", "Effect", "95% interval", "Case W/T/L", "Seed W/T/L"), effects),
        "## Integrity checks",
        f"Replay checks cover {replays} baseline runs on seed {seeds[0]} at stock and 50%. "
        "The C comparison includes reported work in the static answer digest. "
        f"111 and View differ on {sum(v['111']['answer_hash'] != v['view']['answer_hash'] for v in stream.values())} "
        f"of {len(stream)} stream answer digests, including reported work.",
        table(("Failure", "Count"), checks.items()),
        table(("C on", "C off", "Different static answers"), ((on, off, c_changes[on]) for on, off in C_PAIRS)),
        *static_tables(static, stress), *stream_tables(stream)
    ]) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--seeds", type=int, nargs="+", default=SEEDS, help="development numbers for debugging")
    args = parser.parse_args()
    (args.directory / "tables.md").write_text(report(args.directory, args.seeds), encoding="utf-8")
