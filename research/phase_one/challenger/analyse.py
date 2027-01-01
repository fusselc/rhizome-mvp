"""Verdicts on the preregistered hypotheses, and every table the report quotes.

    python3 -m challenger.analyse results

Reads the files written by challenger.evaluate and challenger.limits. Writes verdicts.json and
tables.md next to them. Where the preregistration left a reading open, READINGS.md says which
one is used here; it was committed with the frozen code.
"""

import json
import math
import random
import statistics
import sys
from collections import defaultdict
from pathlib import Path

RESAMPLES = 10_000
median = statistics.median
OURS, FRONTIER, PREFIX = "counts:adaptive", "astra:frontier", "astra:prefix"


def interval(clusters, statistic):
    """[estimate, low, high]: 95% percentile bootstrap over whole clusters."""
    rng = random.Random(0)
    draws = sorted(statistic(rng.choices(clusters, k=len(clusters))) for _ in range(RESAMPLES))
    return [statistic(clusters), draws[int(0.025 * RESAMPLES)], draws[int(0.975 * RESAMPLES) - 1]]


def share(pairs):
    return 100 * sum(a for a, _ in pairs) / sum(b for _, b in pairs)


def points(rows, a, b):
    """Coverage of a minus coverage of b in percentage points. rows: seed -> system -> [num, den]."""
    return interval([(r[a], r[b]) for r in rows.values()],
                    lambda s: share([x for x, _ in s]) - share([y for _, y in s]))


def ratio(ours, theirs):
    """Median over packets of the ratio of per-packet costs."""
    return interval([ours[s] / theirs[s] for s in ours], median)


def by_seed(rows, part):
    """seed -> system -> [num, den], pooled over everything else in the rows."""
    out = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    for r in rows:
        cell = out[r["seed"]][r["system"]]
        cell[0] += r[part][0]
        cell[1] += r[part][1]
    return out


def show(x, digits=2):
    if isinstance(x, list):
        return f"{x[0]:.{digits}f} ({x[1]:.{digits}f} to {x[2]:.{digits}f})"
    return f"{x:,.{digits}f}" if isinstance(x, float) else str(x)


class Report:
    def __init__(self):
        self.lines, self.verdicts = [], {}

    def table(self, title, head, rows, digits=2):
        self.lines += [f"## {title}", "", "| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
        self.lines += ["| " + " | ".join(show(c, digits) for c in row) + " |" for row in rows]
        self.lines.append("")

    def verdict(self, name, holds, **evidence):
        self.verdicts[name] = {"holds": bool(holds), **evidence}


def column(rows, value):
    """system -> seed -> value"""
    out = defaultdict(dict)
    for r in rows:
        out[r["system"]][r["seed"]] = value(r)
    return out


def full_solves(out, data):
    rows, warm = data["full"], data["warm"]
    cpu = column(rows, lambda r: median(r["cpu_ms"]))
    rss = column(rows, lambda r: median(r["max_rss_kib"]))
    image = column(data["footprint"], lambda r: r["hwm_kib"])
    above = {n: {s: v - cpu["floor"][s] for s, v in d.items()} for n, d in cpu.items()}
    historical = [n for n in cpu if n.split(":")[0] in ("official", "astra", "cell")]
    table = []
    for n in cpu:
        mine = [r for r in rows if r["system"] == n]
        table.append([n, median(cpu[n].values()), ratio(cpu["counts"], cpu[n]), median(above[n].values()),
                      median(rss[n].values()) / 1024, median(image[n].values()) / 1024,
                      median(warm[n].values()) if n in warm else "", share([r["laws"] for r in mine]),
                      share([r["claims"] for r in mine]), share([r["traces"] for r in mine]),
                      sum(r["wrong"] for r in mine)])
    out.table("Full solves, baseline profile", ["system", "cold CPU ms", "ours / theirs", "above floor ms",
              "sandbox RSS MiB", "own peak RSS MiB", "warm CPU ms", "laws %", "claims %", "traces %", "wrong"], table)
    cheapest = min(historical, key=lambda n: median(cpu[n].values()))
    mine = [r for r in rows if r["system"] == "counts"]
    events = data["exact"]
    complete = all(r[p][0] == r[p][1] for r in mine for p in ("laws", "records", "claims", "traces"))
    errors = sum(r["wrong"] for r in mine) + sum(r["disagreements"] for r in events)
    out.verdict("H1", complete and not errors, packets=len(mine), complete=complete, errors=errors,
                stream_reports=sum(r["reports"] for r in events))
    gross = ratio(cpu["counts"], cpu[cheapest])
    net = ratio(above["counts"], above[cheapest])
    extra = {k: (median(d["counts"].values()) - min(median(d[n].values()) for n in historical)) / 1024
             for k, d in (("sandbox", rss), ("own", image))}
    out.verdict("H2", gross[0] <= 0.8 and net[0] <= 0.25 and max(extra.values()) <= 1, cheapest=cheapest,
                cpu_ratio=gross, cpu_ratio_above_floor=net, extra_rss_mib=extra)
    speed, kept = ({n: median(d.values()) for n, d in w.items()} for w in (warm, data["warm_indexed"]))
    full, quarter = "counts", "astra:frontier@25"
    out.verdict("H3", kept[full] < kept[quarter],  # "everything warm" includes their index: DEVIATIONS.md
                ratio=ratio(data["warm_indexed"][full], data["warm_indexed"][quarter]), ours_ms=kept[full],
                frontier_ms=kept[quarter], as_frozen={"holds": speed[full] < speed[quarter],
                                                      "ratio": ratio(warm[full], warm[quarter])})
    out.table("Warm CPU, one process, as frozen (Group A compiles its index again in every call)",
              ["system", "ms per world", "ours / theirs"], [[n, speed[n], ratio(warm[full], warm[n])] for n in warm])
    out.table("Warm CPU, one process, Group A's index kept between calls", ["system", "ms per world", "ours / theirs"],
              [[n, kept[n], ratio(data["warm_indexed"][full], d)] for n, d in data["warm_indexed"].items()])
    compiling = speed["astra:frontier"] - kept["astra:frontier"]
    out.lines += [f"Compiling Group A's index takes about {compiling:.0f} ms per process. Its plain full solve then saves "
                  f"{kept[full] - kept['astra:prefix']:.2f} ms per world against ours, so it pays for itself after about "
                  f"{compiling / (kept[full] - kept['astra:prefix']):.0f} worlds in one process.", ""]
    return cpu


def budgeted(out, data, cpu):
    rows = data["budget"]
    systems = list(dict.fromkeys(r["system"] for r in rows))
    parts = {p: by_seed(rows, p) for p in ("claims", "laws", "records", "held_out")}
    out.table("Record budget, pooled over five profiles and 25/50/75%",
              ["system", "queried claims %", "laws %", "records %", "claims not queried %", "CPU ms (Group A: index included)", "wrong"],
              [[n, *(share([d[n] for d in parts[p].values()]) for p in parts),
                median([r["cpu_ms"] for r in rows if r["system"] == n]),
                sum(r["wrong"] for r in rows if r["system"] == n)] for n in systems])
    for key in ("profile", "cap"):
        cells = list(dict.fromkeys(r[key] for r in rows))
        out.table(f"Queried claims % by {key}", ["system", *map(str, cells)],
                  [[n, *(share([r["claims"] for r in rows if r["system"] == n and r[key] == c]) for c in cells)]
                   for n in systems])
    gain = {p: points(parts[p], OURS, FRONTIER) for p in parts}
    out.verdict("H6", gain["claims"][1] > -2, points_over_frontier=gain)
    out.verdict("H6s", gain["claims"][1] > 0, points_over_frontier=gain["claims"])
    clash = points(parts["claims"], "counts:adaptive_clash", OURS)
    change = interval([r["adaptive_clash"] / r["adaptive"] for r in data["clash"]], median)
    out.verdict("H4", change[0] >= 0.98 and clash[0] < 3, full_cpu_ratio_warm=change,
                full_cpu_ratio_cold=ratio(cpu["counts:adaptive_clash"], cpu["counts"]), coverage_points=clash)

    def closed(sample):
        ours, low, high = (share([s[i] for s in sample]) for i in range(3))
        return (ours - low) / (high - low)

    fraction = interval([(d["counts:static"], d[PREFIX], d[FRONTIER]) for d in parts["claims"].values()], closed)
    out.verdict("H7", fraction[0] >= 0.5, share_of_gap_closed=fraction)
    laws, other = (points(parts[p], FRONTIER, PREFIX) for p in ("laws", "held_out"))
    out.verdict("H8", laws[0] < 0 and other[0] <= 0, law_points=laws, not_queried_points=other,
                ours_law_points=points(parts["laws"], OURS, PREFIX))

    small = data["allowance"]
    names = list(dict.fromkeys(r["system"] for r in small))
    shares = sorted({r["share"] for r in small})
    out.table("Same unit as `table`: claims % / laws % at a share of the official allowance",
              ["system", *(f"{s}%" for s in shares)],
              [[n, *(" / ".join(f"{share([r[p] for r in small if r['system'] == n and r['share'] == s]):.1f}"
                                for p in ("claims", "laws")) for s in shares)] for n in names])

    table = []
    for profile in dict.fromkeys(r["profile"] for r in data["settle"]):
        rows = [r for r in data["settle"] if r["profile"] == profile]
        saved = [r["records"] - r["settle"]["reads"] for r in rows]
        extra = [r["settle"]["cpu_ms"] - r["all"]["cpu_ms"] for r in rows]
        table.append([profile, median([r["records"] for r in rows]), median([r["settle"]["reads"] for r in rows]),
                      share([(s, r["records"]) for s, r in zip(saved, rows)]), median(extra),
                      sum(extra) / sum(saved), share([r["settle"]["laws"] for r in rows]),
                      share([r["settle"]["claims"] for r in rows])])
    out.table("Reading until every query is settled", ["profile", "records", "records read", "records saved %",
              "extra CPU ms", "break-even ms per record", "laws still recovered %", "claims %"], table)


def revision(out, data):
    rows = data["stream"]
    cost = defaultdict(dict)
    for r in rows:
        cost[r["rho"], r["mode"], r["system"]][r["seed"]] = r["cpu_ms"]
    systems = list(dict.fromkeys(r["system"] for r in rows))
    for mode in ("quiet", "reports", "audit"):
        title = {"quiet": "applying events only", "reports": "full report after every event", "audit": "one audit at the end"}
        out.table(f"Revision, {title[mode]}: CPU ms per world", ["system", "no withdrawal", "10%", "30%"],
                  [[n, *(median(cost[rho, mode, n].values()) for rho in (0, 10, 30))] for n in systems])
    held = column(data["memory"], lambda r: r["held_kib"])
    peak = column(data["memory"], lambda r: r["peak_kib"])
    out.table("Traced memory for eight live laws, KiB", ["system", "held at the end", "peak", "ours / theirs, held"],
              [[n, median(held[n].values()), median(peak[n].values()), ratio(held["counts"], held[n])] for n in systems])
    cpu = {mode: {rho: ratio(cost[rho, mode, "counts"], cost[rho, mode, "ledger"]) for rho in (0, 10, 30)}
           for mode in ("quiet", "reports", "audit")}
    memory = ratio(held["counts"], held["ledger"])
    wrong = sum(r["disagreements"] for r in data["exact"])
    out.verdict("H5", not wrong and max(v[0] for v in cpu["quiet"].values()) <= 0.5 and memory[0] <= 0.25,
                errors=wrong, cpu_ratio=cpu, memory_ratio=memory)


def assumptions(out, data):
    d = data["limits"]
    bound = d["unknown_bound"]

    def rate(row):
        return 100 * row["wrong"] / row["definite"] if row["definite"] else 0.0

    bounds = ("0", "1", "2", "3", "4", "5", "least", "least+1")
    for title, cell in (
        ("wrong share of definite labels, %", rate), ("laws where no rule fits, %", lambda r: 100 * r["alarm"] / r["laws"]),
        ("labels that are definite, %", lambda r: 100 * r["definite"] / r["records"]),
        ("wrong settled laws / settled laws", lambda r: f"{r['settled_wrong']} / {r['settled']}")):
        out.table(f"Assumed fault bound against true faults: {title}", ["true faults", *(f"K = {b}" for b in bounds)],
                  [[f, *(cell(bound[f"{f}|{b}"]) for b in bounds)] for f in range(6)])
    one_more = bound["3|2"]
    out.verdict("H9", rate(one_more) > 5 and one_more["alarm"] < one_more["laws"] / 2, wrong_percent=rate(one_more),
                wrong=one_more["wrong"], definite=one_more["definite"], alarm=one_more["alarm"], laws=one_more["laws"],
                every_case={f"{f}|{k}": [rate(bound[f"{f}|{k}"]), bound[f"{f}|{k}"]["alarm"]] for f in range(1, 6) for k in range(f)})

    copies = d["copied_evidence"]
    out.table("One wrong source in m copies, K = 2", ["records besides", "m", "true rule excluded %", "no rule fits %",
              "definite labels", "wrong", "laws with a wrong label %", "wrong, counted by source",
              "laws with a wrong label after one copy is withdrawn %"],
              [[*k.split("|"), 100 * r["true_rule_excluded"] / r["laws"], 100 * r["alarm"] / r["laws"], r["definite"],
                r["wrong"], 100 * r["laws_with_wrong"] / r["laws"], r["fixed_wrong"],
                100 * r["after_withdrawal_laws_with_wrong"] / r["laws"]] for k, r in copies.items()])
    thrice = {size: copies[f"{size}|3"] for size in ("official", "5")}
    main = thrice["official"]
    removed = 1 - main["fixed_wrong"] / main["wrong"] if main["wrong"] else None
    out.verdict("H10", main["true_rule_excluded"] == main["laws"] and main["laws_with_wrong"] >= main["laws"] / 2
                and removed is not None and removed >= 0.95,
                **{size: {k: r[k] for k in ("laws", "true_rule_excluded", "alarm", "definite", "wrong", "laws_with_wrong",
                                            "fixed_wrong", "fixed_definite")} for size, r in thrice.items()})

    official = defaultdict(int)
    for w in d["abstention_official"]:
        for k, v in w.items():
            if isinstance(v, dict):
                for t, n in v.items():
                    official[k, t] += n
            else:
                official[k] += v
    own, table, best = d["abstention"], [], None
    for t in own["answered"]:
        row = [100 * own["answered"][t] / own["undetermined"], 100 * own["wrong"][t] / max(1, own["answered"][t])]
        table.append([t, *row, 100 * official["answered", t] / max(1, official["undetermined"]),
                      100 * official["wrong", t] / max(1, official["answered", t])])
        if row[0] >= 25 and row[1] <= 5:
            best = best or [t, *row]
    out.table("Answering undetermined records by posterior threshold", ["threshold", "our cases: answered %",
              "wrong %", "official worlds: answered %", "wrong %"], table)
    out.verdict("H11", best, first_threshold=best, undetermined=own["undetermined"], records=own["records"],
                open_laws=own["open_laws"], laws=own["laws"], strict_wrong=own["strict_wrong"],
                official={k: official[k] for k in ("records", "undetermined", "laws", "open_laws", "strict_wrong")})

    graph = d["graph_cost"]
    sizes = sorted({int(k.split("|")[0]) for k in graph})
    tracers = list(dict.fromkeys(k.split("|")[1] for k in graph))
    out.table("Tracing CPU ms by number of claims", ["tracer", *map(str, sizes)],
              [[t, *(graph[f"{n}|{t}"]["cpu_ms"] for n in sizes)] for t in tracers])
    large = [n for n in sizes if n >= 2000]
    sets, chains = ({n: graph[f"{n}|rhizome"]["cpu_ms"] / graph[f"{n}|{t}"]["cpu_ms"] for n in large}
                    for t in ("counts-sets", "symbolic"))
    steps = {n: [graph[f"{n}|{t}"]["chain_steps"] for t in ("rhizome", "symbolic", "table")] for n in large}
    out.verdict("H12", min(sets.values()) >= 5, over_sets_only=sets, over_sets_with_chains=chains,
                chain_steps_rhizome_symbolic_table=steps)

    gone = {k: sum(w[k] for w in d["withdrawal"]) for k in d["withdrawal"][0]}
    pairs = sum(w["withdrawals"] * w["verdicts"] for w in d["withdrawal"])
    stale = interval([(w["stale"] + w["own_stale"], w["withdrawals"] * w["verdicts"]) for w in d["withdrawal"]], share)
    opened = interval([(w["reopened_fixed"], w["laws_settled"]) for w in d["withdrawal"]], share)
    out.verdict("H13", stale[0] >= 1 and opened[0] >= 10, stale_percent=stale, pairs=pairs, reopened_percent=opened,
                withdrawals=gone["withdrawals"], with_stale=gone["withdrawals_with_stale"],
                same_law_pairs=gone["pairs"] + gone["own_pairs"], stale=gone["stale"] + gone["own_stale"],
                faults_withdrawn=gone["laws_settled"], reopened=gone["reopened_fixed"],
                reopened_with_lower_bound=gone["reopened_lowered"])

    units = d["bound_savings"]
    out.table("Group B's search with its fault bound set to k: units, and what the conflict bound saves",
              ["k", "flat", "own bound (reorder)", "conflict bound", "conflict bound saves over reorder %"],
              [[k, *(median([w[f"{k}|{b}"] for w in units]) for b in ("flat", "reorder", "constraint")),
                100 - share([(w[f"{k}|constraint"], w[f"{k}|reorder"]) for w in units])] for k in range(5)])

    grow = d["growth"]
    sizes = sorted({int(k.split("|")[0]) for k in grow})
    names = list(dict.fromkeys(k.split("|")[1] for k in grow))
    for key, title in (("event_ms", "CPU ms per event"), ("held_kib", "traced KiB held")):
        out.table(f"One law growing to n records: {title}", ["system", *(f"n = {n}" for n in sizes)],
                  [[s, *(grow[f"{n}|{s}"][key] for n in sizes)] for s in names], 3 if key == "event_ms" else 0)

    scale = d["scale"]
    out.table("Hypothesis space enlarged: CPU ms per law, indexes included", ["times", "one-input rules", "counts", "consensus"],
              [[f, r["one_input_rules"], r["counts"], r["consensus"]] for f, r in scale.items()])
    slope = math.log(scale["64"]["counts"] / scale["8"]["counts"]) / math.log(8)
    crossing = [int(f) for f, r in scale.items() if r["consensus"] < r["counts"]]
    out.verdict("H14", 0.8 <= slope <= 1.2 and crossing, slope_8_to_64=slope, consensus_faster_at=crossing,
                disagreements=sum(r["disagreements"] for r in scale.values()))


def main(folder):
    folder = Path(folder)
    data = {p.stem: json.loads(p.read_text()) for p in folder.glob("*.json")}
    out = Report()
    cpu = full_solves(out, data)
    budgeted(out, data, cpu)
    revision(out, data)
    assumptions(out, data)
    order = sorted(out.verdicts, key=lambda h: (int(h[1:].rstrip("s")), h))
    (folder / "verdicts.json").write_text(json.dumps({h: out.verdicts[h] for h in order}, indent=1) + "\n")
    (folder / "tables.md").write_text("# Tables\n\nWritten by `challenger.analyse`. Do not edit.\n\n" + "\n".join(out.lines))
    for h in order:
        print(h, "holds" if out.verdicts[h]["holds"] else "fails")


if __name__ == "__main__":
    main(sys.argv[1])
