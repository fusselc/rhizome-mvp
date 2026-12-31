"""Applies the preregistered thresholds and gates: python -m lab.analyze DIR

Reads a.json, b.json and cpu.json, writes summary.json and tables.md. Frozen together with
the candidates. Where the preregistration left something open, the stricter reading is used:
the ledger must pass the rival and ablation gates both with and without the final audit, and
the pool of rivals includes the `+spread` cells, which were added after registration.
"""

import json
import random
import sys
from pathlib import Path

from .static import CORES
from .study import ALLOWANCES, RHOS

RESAMPLES = 10_000
PRIMARY = "10"
SYSTEMS = ("recompute", "live", "view", "ledger")


def ratio(xs, ys):
    """Pooled sum(xs) / sum(ys), with a 95 percent interval from resampling worlds."""
    rng, n, pairs = random.Random(20261231), len(xs), list(zip(xs, ys))
    draws = []
    for _ in range(RESAMPLES):
        sample = rng.choices(pairs, k=n)
        draws.append(sum(p[0] for p in sample) / sum(p[1] for p in sample))
    draws.sort()
    return {
        "ratio": round(sum(xs) / sum(ys), 4),
        "low": round(draws[int(0.025 * RESAMPLES)], 4),
        "high": round(draws[int(0.975 * RESAMPLES) - 1], 4),
    }


def gates(exact, rival, cpu, ablation):
    checks = {
        "exact": exact,
        "beats strongest rival by 10 percent": rival["ratio"] <= 0.9 and rival["high"] < 1,
        "less cpu than that rival": cpu < 1,
        "beats its ablation by 5 percent": ablation <= 0.95,
    }
    return {"passes": all(checks.values()), "checks": checks, "units": rival, "cpu": cpu, "ablation": ablation}


def _share(pairs):
    num, den = sum(p[0] for p in pairs), sum(p[1] for p in pairs)
    return round(num / den, 4) if den else None


def analyse(directory):
    a, b, cpu = (json.loads((directory / f"{n}.json").read_text())["worlds"] for n in ("a", "b", "cpu"))
    assert [w["seed"] for w in a] == [w["seed"] for w in b] == [w["seed"] for w in cpu]
    names = list(a[0]["cells"])
    full = [n for n in names if n.startswith("100|")]

    def cost(name, allowance=100, kind="inference"):
        return [w["cells"][f"{allowance}|{name}"][kind] for w in a]

    def quality(name, allowance, metric):
        return _share([w["cells"][f"{allowance}|{name}"][metric] for w in a])

    def units(system, rho=PRIMARY, audit=False):
        rows = [w["rho"][rho]["systems"][system] for w in b]
        return [r["stream"] + (r["audit"] if audit else 0) for r in rows]

    def ms(name):
        return [w["ms"][name] for w in cpu]

    def pooled(xs, ys):
        return round(sum(xs) / sum(ys), 4)

    metrics = ("rules", "f1", "records", "tracing", "claims")
    inexact = sorted({n[4:] for n in full for w in a if any(w["cells"][n][m][0] != w["cells"][n][m][1] for m in metrics)})
    invalid = sum(not c["valid"] for w in a for c in w["cells"].values())
    wrong = sum(c["wrong"] for w in a for c in w["cells"].values())
    disagreements = {s: sum(r["systems"][s]["disagreements"] for w in b for r in w["rho"].values()) for s in SYSTEMS}

    h = {}

    def judge(key, held, **evidence):
        h[key] = {"held": bool(held), **evidence}

    tight = ALLOWANCES[1:]
    pairs = {t: (quality("table/clash/flat", t, "f1"), quality("published:rhizome", t, "f1")) for t in tight}
    judge("A1", all(x >= y for x, y in pairs.values()), **{"conflict F1, table/clash/flat and rhizome": pairs})
    pairs = {t: (quality("early/cheap/flat", t, "rules"), quality("early/clash/flat", t, "rules")) for t in tight}
    judge("A2", all(x > y for x, y in pairs.values()), **{"rules, cheap and clash": pairs})
    pair = quality("early/clash/flat", 2, "f1"), quality("early/cheap/flat", 2, "f1")
    judge("A3", pair[0] > pair[1], **{"conflict F1 at 2 percent, clash and cheap": pair})
    r = ratio(cost("early/id/flat"), cost("table/id/flat"))
    judge("A4", r["ratio"] <= 0.8, **{"early / table": r})
    for key, core in (("A5", "graph"), ("A6", "early")):
        rs = {other: ratio(cost(f"{core}/id/constraint"), cost(f"{core}/id/{other}")) for other in ("reorder", "flat")}
        judge(key, all(r["ratio"] <= 0.9 for r in rs.values()), **{f"constraint / {o}": r for o, r in rs.items()})
    for key, x, y, limit in (("B1", "view", "recompute", 0.5), ("B2", "ledger", "view", 0.5), ("B3", "ledger", "live", 0.8)):
        r = ratio(units(x), units(y))
        judge(key, r["ratio"] <= limit, **{f"{x} / {y}": r})
    rs = {o: ratio(ms("b|ledger"), ms(f"b|{o}")) for o in SYSTEMS[:3]}
    judge("B4", all(r["ratio"] < 1 for r in rs.values()), **{f"cpu, ledger / {o}": r for o, r in rs.items()})

    def flattening(rho):
        rows = [w["rho"][str(rho)]["flattening"] for w in b]
        t = {k: sum(r[k] for r in rows) for k in rows[0]}
        return t | {f"{k} share": round(t[k] / t["events"], 4) for k in ("flat_wrong", "plural_silent", "flat_right_while_silent")} | {
            "flat right, given silence": round(t["flat_right_while_silent"] / t["plural_silent"], 4)
        }

    def revision(rho):
        rows = [w["rho"][str(rho)]["revision"] for w in b]
        return {k: sum(r[k] for r in rows) for k in rows[0]}

    flat = {str(rho): flattening(rho) for rho in RHOS}
    judge("C1", flat[PRIMARY]["flat_wrong share"] >= 0.25, share=flat[PRIMARY]["flat_wrong share"])
    judge("C2", flat[PRIMARY]["plural_silent share"] >= 0.5, share=flat[PRIMARY]["plural_silent share"])

    # Selection gates. At full allowance every law is searched, so the order changes nothing.
    without = [n[4:] for n in full if "/constraint" not in n]
    rival = min(without, key=lambda n: (sum(cost(n)), not n.startswith(tuple(CORES)), n))
    best = min((f"{core}/id/constraint{extra}" for core in CORES for extra in ("", "+spread")), key=lambda n: sum(cost(n)))
    rival_cpu = "/".join((rival.split("/")[0], "id", rival.split("/")[-1])) if "/" in rival else None
    verdicts = {
        "conflict as a constraint": {
            "candidate": best, "rival": rival,
            **gates(best not in inexact and not invalid, ratio(cost(best), cost(rival)),
                    pooled(ms(f"a|{best}"), ms(f"a|{rival_cpu}")) if rival_cpu else float("inf"),
                    pooled(cost(best), cost(best.replace("constraint", "reorder")))),
        },
    }  # fmt: skip
    for audit in (False, True):
        other = min(SYSTEMS[:3], key=lambda s: sum(units(s, audit=audit)))
        verdicts["ledger, " + ("stream and audit" if audit else "stream only")] = {
            "candidate": "ledger", "rival": other,
            **gates(not disagreements["ledger"], ratio(units("ledger", audit=audit), units(other, audit=audit)),
                    pooled(ms("b|ledger"), ms(f"b|{other}")), pooled(units("ledger", audit=audit), units("live", audit=audit))),
        }  # fmt: skip
    return {
        "worlds": len(a),
        "integrity": {"inexact at full allowance": inexact, "invalid answers": invalid, "wrong claims at any allowance": wrong,
                      "stream and audit disagreements with the oracle": disagreements,
                      "events checked": sum(r["revision"]["events"] for w in b for r in w["rho"].values())},
        "hypotheses": h,
        "gates": verdicts,
        "study a": {
            f"{t}|{n}": {**{m: quality(n, t, m) for m in metrics}, "inference": sum(cost(n, t)), "traversal": sum(cost(n, t, "traversal"))}
            for t in ALLOWANCES for n in [x[4:] for x in full]
        },
        "laws by minimum loss": {str(k): sum(w["loss_per_law"].count(k) for w in a) for k in range(3)},
        "study b": {
            str(rho): {s: {"stream": sum(units(s, str(rho))), "stream and audit": sum(units(s, str(rho), True)),
                           "peak cells, largest law": max(w["rho"][str(rho)]["systems"][s]["peak_cells"] for w in b)} for s in SYSTEMS}
            for rho in RHOS
        },
        "revision": {str(rho): revision(rho) for rho in RHOS},
        "study c": flat,
        "cpu ms": {n: round(sum(ms(n)), 1) for n in cpu[0]["ms"]},
    }  # fmt: skip


def _table(head, rows):
    return ["| " + " | ".join(head) + " |", "|---" * len(head) + "|", *("| " + " | ".join(map(str, r)) + " |" for r in rows), ""]


def tables(s):
    lines = ["<!-- Written by lab.analyze. Do not edit by hand. -->", f"{s['worlds']} worlds. Totals are pooled over worlds.", ""]
    lines += ["## Hypotheses", ""] + _table(("#", "Held", "Evidence"), [
        (k, "yes" if v["held"] else "**no**", json.dumps({x: y for x, y in v.items() if x != "held"})) for k, v in s["hypotheses"].items()])  # fmt: skip
    lines += ["## Gates", ""] + _table(("Mechanism", "Passes", "Candidate", "Rival", "Units / rival", "CPU / rival", "Units / ablation"), [
        (k, "yes" if v["passes"] else "**no**", v["candidate"], v["rival"], v["units"], v["cpu"], v["ablation"])
        for k, v in s["gates"].items()])  # fmt: skip
    head = ("Core / order / bound", "Rules", "Conflict F1", "Record labels", "Tracing", "Claim labels", "Inference", "Traversal")
    for t in ALLOWANCES:
        rows = [(n.split("|")[1], *(v[m] for m in ("rules", "f1", "records", "tracing", "claims")), v["inference"], v["traversal"])
                for n, v in s["study a"].items() if n.startswith(f"{t}|")]  # fmt: skip
        lines += [f"## Study A, {t} percent inference allowance", ""] + _table(head, rows)
    rows = [(f"{rho}%", n, *v.values()) for rho, by in s["study b"].items() for n, v in by.items()]
    lines += ["## Study B", ""] + _table(("Retraction", "System", "Stream", "Stream and audit", "Peak cells in one law"), rows)
    lines += _table(("Retraction", *s["revision"]["10"]), [(f"{r}%", *v.values()) for r, v in s["revision"].items()])
    lines += ["## Study C", ""] + _table(("Retraction", *s["study c"]["10"]), [(f"{r}%", *v.values()) for r, v in s["study c"].items()])
    lines += ["## CPU", ""] + _table(("Job", "ms"), s["cpu ms"].items())
    return "\n".join(lines)


def main():
    directory = Path(sys.argv[1])
    summary = analyse(directory)
    (directory / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    (directory / "tables.md").write_text(tables(summary))
    print(json.dumps({k: summary[k] for k in ("integrity", "hypotheses", "gates")}, indent=1))


if __name__ == "__main__":
    main()
