"""Validate the paired design and regenerate the numeric appendix from the committed data."""

import argparse
import csv
import json
from fractions import Fraction
from pathlib import Path
from statistics import mean, median, quantiles

from genesis.contract.codec import dumps, sha256
from genesis.contract.packet import SYSTEMS

from .solver import POLICIES
from .study import RESOURCES, STOCK, STRESS, staging

ALL = SYSTEMS + POLICIES
SEEDS = range(1, 11)
CAPS = ("25", "50", "75")
CONTRASTS = (
    ("adaptive", "cheap"), ("adaptive", "popular"), ("adaptive", "shuffled"),
    ("adaptive", "wait"), ("adaptive", "plan"), ("frontier", "plan"),
    ("frontier", "prefix"), ("frontier", "adaptive"), ("frontier", "masked"),
    ("prefix", "plan"), ("rhizome", "graph"), ("rhizome", "rhizome_shuffled"),
)


def cases():
    return [(s, p, c) for s in SEEDS for p in STRESS for c in CAPS]


def load(directory):
    meta = json.loads((directory / "run.json").read_text(encoding="utf-8"))
    for key, code in zip(("controls", "astra"), staging(), strict=True):
        if meta["staging_sha256"][key] != sha256(dumps(code)):
            raise ValueError(f"{key} solver code changed since measurement")
    expected = set(cases()) | {(s, p, "stock") for s in SEEDS for p in STOCK}
    data = {key: {} for key in expected}
    with (directory / "results.csv").open(encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            key = (int(row["seed"]), row["profile"], row["cap"])
            name = row["policy"]
            if name in data[key]:
                raise ValueError(f"duplicate {key} {name}")
            for k in row.keys() - {"seed", "profile", "cap", "policy", "packet_sha256", "answer_sha256"}:
                row[k] = int(row[k])
                if row[k] < 0:
                    raise ValueError(k)
            if row["claims"] > row["traces"] or row["traces"] > row["total_claims"]:
                raise ValueError(f"bad trace count {key} {name}")
            if sum(row[k] for k in ("tainted", "sound", "indeterminate")) != row["claims"]:
                raise ValueError(f"bad status count {key} {name}")
            for k in ("laws", "records", "claims"):
                if row[k] > row["total_" + k]:
                    raise ValueError(k)
                if key[1:] == ("baseline", "stock") and row[k] != row["total_" + k]:
                    raise ValueError(f"incomplete full-budget run {name}")
            if any(row[w] > row[w + "_limit"] for w in ("inference", "traversal")):
                raise ValueError(f"over budget {key} {name}")
            if key[2] != "stock" and row["inference_limit"] != int(key[2]) * row["total_records"] // 100:
                raise ValueError(f"wrong cap {key} {name}")
            data[key][name] = row
    for key, runs in data.items():
        if set(runs) != set(ALL):
            raise ValueError(f"missing or extra policies {key}")
        for k in ("packet_sha256", "inference_limit", "traversal_limit", "total_claims", "total_records",
                  "total_laws", "total_tainted", "total_sound", "total_indeterminate"):
            if len({r[k] for r in runs.values()}) != 1:
                raise ValueError(f"unpaired {key} {k}")
        for k in ("inference", "traversal", "traces"):
            if runs["frontier"][k] != runs["masked"][k]:
                raise ValueError(f"unmatched ablation {key}")
    return data


def table(header, rows, *, last=False):
    print("| " + " | ".join(header) + " |")
    print("|" + "---|" * len(header))
    for row in rows:
        print("| " + " | ".join(map(str, row)) + " |")
    if not last:
        print()


def coverage(row, kind="claims"):
    denominator = "total_claims" if kind == "traces" else "total_" + kind
    return 100 * Fraction(row[kind], row[denominator])


def distribution(rows, key):
    values = [r[key] for r in rows]
    p90 = quantiles(values, n=10, method="inclusive")[8]
    return f"{median(values):g} / {p90:g}"


def counts(ds):
    return f"{sum(d > 0 for d in ds)}/{ds.count(0)}/{sum(d < 0 for d in ds)}"


def compare(data, reference):
    """Expect identical packet/answer hashes and scores. Timings and RSS may vary."""
    for key, runs in data.items():
        for name, row in runs.items():
            other = reference[key][name]
            if any(row[k] != other[k] for k in row.keys() - set(RESOURCES)):
                raise ValueError(f"reproduction differs at {key} {name}")


def diagnostic(data, source):
    bounds = {}
    with source.open(encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            key = (int(row["seed"]), row["profile"], row["cap"])
            total = int(row["total_claims"])
            best = int(row["ceiling"])
            if key in bounds or row["packet_sha256"] != data[key]["plan"]["packet_sha256"]:
                raise ValueError(f"unpaired upper bound {key}")
            if total != data[key]["plan"]["total_claims"] or not 0 <= best <= total:
                raise ValueError(f"wrong denominator or bound {key}")
            for name in ("cheap", "popular", "adaptive", "plan", "wait", "shuffled", "masked"):
                if data[key][name]["claims"] > best:
                    raise ValueError(f"{name} exceeded whole-law bound {key}")
            bounds[key] = 100 * Fraction(best, total)
    if set(bounds) != set(cases()):
        raise ValueError("incomplete upper bounds")

    print("## Secondary diagnostic\n")
    print("The [post hoc bound](../DIAGNOSTIC.md) grants a whole-law planner perfect foresight.")
    print("Means are percentages. Differences are policy minus bound in percentage points.\n")
    rows = []
    for cap in ("all", *CAPS):
        keys = [k for k in cases() if cap == "all" or k[2] == cap]
        limit = mean(bounds[k] for k in keys)
        for name in ("plan", "prefix", "frontier"):
            gaps = [coverage(data[k][name]) - bounds[k] for k in keys]
            rows.append([cap, name, f"{float(limit):.2f}", f"{float(limit + mean(gaps)):.2f}",
                         f"{float(mean(gaps)):+.2f}", counts(gaps)])
    table(["Cap", "Policy", "Ceiling %", "Claims %", "Gap pp", "Above/tied/below"], rows, last=True)


def report(data):
    stress = cases()
    subsets = {"Stress": stress, **{p: [(s, p, "stock") for s in SEEDS] for p in STOCK}}

    def avg(keys, name, metric="claims"):
        return mean(coverage(data[k][name], metric) for k in keys)

    def diff(a, b, keys):
        return avg(keys, a) - avg(keys, b)

    print("# Numeric appendix\n")
    print("All 190 conditions × 15 policies. Each row in the [raw data](results.csv) is one first run.")
    print("Coverage is the mean percentage correct over all items of that kind per packet.")
    print("Traces count complete source sets with valid chains, including those lacking a verdict.")
    print("Work columns are mean charges. Resource columns give the median / 90th percentile")
    print("(inclusive interpolation) of cold process measurements. RSS is peak resident memory.\n")
    for title, keys in subsets.items():
        print(f"## {title} ({len(keys)} paired conditions)\n")
        rows = []
        for name in ALL:
            group = [data[k][name] for k in keys]
            rows.append([name, *(f"{float(avg(keys, name, m)):.2f}" for m in ("claims", "laws", "records", "traces")),
                         *(f"{mean(r[k] for r in group):.1f}" for k in ("inference", "traversal")),
                         *(distribution(group, m) for m in RESOURCES)])
        table(["Policy", "Claims %", "Laws %", "Records %", "Traces %", "Inference", "Traversal",
               "CPU ms", "Wall ms", "RSS KiB"], rows)

    print("## Paired differences in stress conditions\n")
    print("Left minus right in percentage points. W/T/L counts positive, zero and negative differences.")
    print("Each seed averages 15 conditions. Comparisons use unrounded fractions.\n")
    paired = []
    by_seed = []
    effects = {}
    for a, b in CONTRASTS:
        delta = [diff(a, b, [k]) for k in stress]
        seeds = [diff(a, b, [k for k in stress if k[0] == s]) for s in SEEDS]
        effects[a, b] = (mean(delta), sum(d > 0 for d in seeds))
        paired.append([a, b, f"{float(mean(delta)):+.2f}", counts(delta), counts(seeds)])
        by_seed.append([f"{a} − {b}", *(f"{float(d):+.2f}" for d in seeds)])
    table(["Left", "Right", "Mean pp", "Packet W/T/L", "Seed W/T/L"], paired)
    table(["Difference", *map(str, SEEDS)], by_seed)

    print("## Preregistered decisions\n")
    baseline = subsets["baseline"]
    tight = subsets["inference-1"]
    costs = {}
    for field in ("cpu_ms", "max_rss_kib"):
        medians = {name: median(data[k][name][field] for k in baseline) for name in ALL}
        costs[field] = medians["cheap"] / min(medians[name] for name in SYSTEMS)
    print(f"Cheap used {costs['cpu_ms']:.3f}× the lowest original median CPU and "
          f"{costs['max_rss_kib']:.3f}× the lowest original median RSS at full budget.\n")
    compilation = (all(avg(tight + baseline, "cheap", m) == 100 for m in ("laws", "records", "claims"))
                   and all(avg(tight, n) < avg(tight, "cheap") for n in SYSTEMS)
                   and max(costs.values()) <= 2)
    simple = max(("cheap", "popular"), key=lambda n: avg(stress, n))
    initial = (all(effects["adaptive", b][0] >= 5 for b in ("cheap", "popular", "shuffled"))
               and effects["adaptive", simple][1] >= 8)

    def clears(pair):
        delta, wins = effects[pair]
        return delta >= 5 and wins >= 8

    broader = initial and clears(("adaptive", "plan"))
    frontier = all(clears(("frontier", b)) for b in ("plan", "prefix", "adaptive"))
    table(["Decision", "Passed"], [
        ("Compilation including resource limits", compilation),
        (f"Adaptive initial rule (stronger simple control is {simple})", initial),
        ("Adaptive including Plan", broader),
        ("Frontier against all three comparators", frontier),
    ])

    print("## Claim coverage by profile and cap\n")
    print("Each cell averages ten development seeds. Caps are percentages of one record pass.")
    print("The last two columns are differences in percentage points.\n")
    rows = []
    for p in STRESS:
        for c in CAPS:
            keys = [k for k in stress if k[1:] == (p, c)]
            rows.append([p, c, *(f"{float(avg(keys, name)):.2f}" for name in POLICIES),
                         f"{float(diff('adaptive', 'wait', keys)):+.2f}",
                         f"{float(diff('frontier', 'masked', keys)):+.2f}"])
    table(["Profile", "Cap", *POLICIES, "Adaptive − Wait", "Frontier − Masked"], rows)

    print("## Claim status breakdown in stress conditions\n")
    print("Correct counts pooled within each reference class. Repeated conditions reuse claims.\n")
    rows = []
    for name in ALL:
        group = [data[k][name] for k in stress]
        rows.append([name, *(f"{sum(r[status] for r in group)} / {sum(r['total_' + status] for r in group)}"
                             for status in ("sound", "tainted", "indeterminate"))])
    table(["Policy", "Sound", "Tainted", "Indeterminate"], rows)

    print("## Post hoc check for repeated input packets\n")
    distinct = {}
    for key in stress:
        packet = data[key]["plan"]["packet_sha256"]
        if packet in distinct:
            other = distinct[packet]
            if any(data[key][n]["answer_sha256"] != data[other][n]["answer_sha256"] for n in ALL):
                raise ValueError(f"answers differ on identical inputs {key} {other}")
        distinct[packet] = key
    print(f"Each of {len(distinct)} distinct packet digests gets equal weight for this check.")
    print("All policies produced identical answers on identical inputs. Decision rules use all 150 cases.\n")
    table(["Policy", "All cases %", "Distinct packets %"],
          [[n, f"{float(avg(stress, n)):.2f}", f"{float(avg(distinct.values(), n)):.2f}"] for n in POLICIES])


if __name__ == "__main__":
    committed = Path(__file__).with_name("results")
    parser = argparse.ArgumentParser()
    parser.add_argument("--reproduction", type=Path, help="verify against the committed observations")
    args = parser.parse_args()
    data = load(committed)
    if args.reproduction:
        fresh = load(args.reproduction)
        compare(fresh, data)
        data = fresh
    report(data)
    diagnostic(data, committed / "ceiling.csv")
