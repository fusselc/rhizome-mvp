"""Runs every difficulty profile through the real pipeline: python -m genesis.characterize --out DIR

Software verification only. This shows where the harness is easy, hard or uninformative.
It must not be used to pick the profile on which some system looks best, so every profile,
seed and system is reported, whatever the outcome.

results.json is reproducible byte for byte. timings.json is not.
"""

import argparse
import json
import subprocess
import sys
import tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .contract.packet import SYSTEMS, WORK_KINDS
from .private.config import DIFFICULTY, PROFILES

SEEDS = range(1, 11)

# (section, metric) in scores.json -> short name. Counts are added up over seeds.
METRICS = {
    ("rule_recovery", "accuracy"): "rules",
    ("rule_recovery", "determined_recovered"): "determined laws recovered",
    ("rule_recovery", "underdetermined_shown"): "open laws shown open",
    ("conflict_detection", "f1"): "conflict F1",
    ("conflict_detection", "label_accuracy"): "record labels",
    ("traceability", "exact"): "exact tracing",
    ("traceability", "claim_status_accuracy"): "claim labels",
    ("chain_diagnostic", "clean_chains"): "clean chains (diagnostic)",
    ("chain_diagnostic", "hops"): "hops per chain (diagnostic)",
}
# (better, worse) candidates, and the single thing that differs between the two.
COMPARISONS = {
    ("graph_degree", "graph"): "adds uniform edge weights, so only how many replicates a record has counts",
    ("rhizome", "graph_degree"): "adds edge types: contested edges weigh 90 instead of 10",
    ("rhizome", "rhizome_shuffled"): "puts the same weights on the right edges instead of random ones",
    ("rhizome", "graph"): "all of the above together",
}


def _call(*args, allowed=(0,)):
    done = subprocess.run([sys.executable, "-m", *map(str, args)], capture_output=True, text=True)
    if done.returncode not in allowed:
        raise RuntimeError(f"{args}: exit {done.returncode}\n{done.stdout}{done.stderr}")
    return done.stdout


def run_one(job):
    profile, seed = job
    with tempfile.TemporaryDirectory(prefix="genesis-difficulty-") as tmp:
        base = Path(tmp)
        packet, truth = base / "public/packet.json", base / "private/truth.json"
        made = _call("genesis.generator", "--dev-seed", seed, "--profile", profile,
                     "--public-dir", packet.parent, "--private-dir", truth.parent)  # fmt: skip
        hashes = dict(line.split() for line in made.splitlines())
        _call("genesis.runner", "--packet", packet, "--answers-dir", base / "answers")
        _call("genesis.evaluator", "--packet", packet, "--truth", truth, "--truth-sha256", hashes["truth"],
              "--answers-dir", base / "answers", "--report-dir", base / "report", allowed=(0, 1))  # fmt: skip
        return {
            "profile": profile,
            "seed": seed,
            "limits": json.loads(packet.read_bytes())["limits"],
            "scores": json.loads((base / "report/scores.json").read_bytes()),
            "run": json.loads((base / "report/runtime.json").read_bytes())["run"]["systems"],
        }


def _sum(cells):
    num, den = sum(c["num"] for c in cells), sum(c["den"] for c in cells)
    return {"num": num, "den": den, "value": round(num / den, 4) if den else None}


def _compare(runs, a, b):
    """Win, tie and loss counts of a against b, one world at a time."""
    out = {}
    for (section, metric), name in METRICS.items():
        if name.startswith("hops"):
            continue
        tally = Counter({"win": 0, "tie": 0, "loss": 0, "nothing to measure": 0})
        for run in runs:
            x, y = (run["scores"]["systems"][s][section][metric]["value"] for s in (a, b))
            if x is None or y is None:
                tally["nothing to measure"] += 1
            else:
                tally["win" if x > y else "loss" if x < y else "tie"] += 1
        out[name] = dict(tally)
    for kind in WORK_KINDS:
        reports = [[run["scores"]["systems"][s]["work_self_reported"] for s in (a, b)] for run in runs]
        pairs = [(x[kind], y[kind]) for x, y in reports if x and y]  # failed runs report nothing
        out[f"less {kind} work"] = {
            "win": sum(x < y for x, y in pairs), "tie": sum(x == y for x, y in pairs), "loss": sum(x > y for x, y in pairs),
            "total ratio": round(sum(x for x, _ in pairs) / total, 4) if (total := sum(y for _, y in pairs)) else None,
        }  # fmt: skip
    return out


def summarise(runs):
    systems = {}
    for name in SYSTEMS:
        mine = [run["scores"]["systems"][name] for run in runs]
        systems[name] = {
            "execution": dict(sorted(Counter(s["execution"]["reason"] or s["execution"]["status"] for s in mine).items())),
            "rule verdicts": dict(sorted(Counter(v for s in mine for v in s["rule_recovery"]["verdicts"].values()).items())),
            **{label: _sum([s[section][metric] for s in mine]) for (section, metric), label in METRICS.items()},
            "work": {
                kind: {
                    "used": sum(s["work_self_reported"][kind] for s in mine if s["work_self_reported"]),
                    "allowed": sum(run["limits"][kind] for run in runs),
                }
                for kind in WORK_KINDS
            },
        }
    return {"systems": systems, "comparisons": {f"{a} vs {b}": _compare(runs, a, b) for a, b in COMPARISONS}}


def _cell(metric):
    return "n/a" if metric["value"] is None else f"{metric['value']:.3f}"


def tables(results):
    """Markdown: one block per profile, then the paired comparisons."""
    groups = {"baseline": "baseline"} | {name: group for group, items in DIFFICULTY.items() for name in items}
    lines = [
        "<!-- Written by genesis.characterize. Do not edit by hand. -->",
        "Pooled over dev seeds 1 to 10. Work is self-reported, in thousands of units for inference.",
        "",
        "| Profile | Varies | System | Rules | Conflict F1 | Record labels | Exact tracing | Claim labels | Clean chains | Inference k | Traversal |",
        "|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    columns = ("rules", "conflict F1", "record labels", "exact tracing", "claim labels", "clean chains (diagnostic)")
    for profile, result in results.items():
        for name, s in result["systems"].items():
            cells = " | ".join(_cell(s[c]) for c in columns)
            work = f"{s['work']['inference']['used'] / 1000:.1f} | {s['work']['traversal']['used']}"
            lines.append(f"| {profile} | {groups[profile]} | {name} | {cells} | {work} |")
    lines += ["", "Paired by world, as wins-ties-losses for the first system. Work: a win means less work.", ""]
    shown = ("rules", "conflict F1", "exact tracing", "clean chains (diagnostic)", "less inference work", "less traversal work")
    for (a, b), what in COMPARISONS.items():
        lines += [f"**{a} against {b}** ({what})", "", "| Profile | " + " | ".join(shown) + " |", "|---" * (len(shown) + 1) + "|"]
        for profile, result in results.items():
            row = result["comparisons"][f"{a} vs {b}"]
            lines.append(f"| {profile} | " + " | ".join("{win}-{tie}-{loss}".format(**row[c]) for c in shown) + " |")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(prog="genesis.characterize")
    parser.add_argument("--out", type=Path, required=True, help="new directory")
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args(argv)
    args.out.mkdir(parents=True, exist_ok=False)
    jobs = [(profile, seed) for profile in PROFILES for seed in SEEDS]
    with ThreadPoolExecutor(args.jobs) as pool:
        runs = list(pool.map(run_one, jobs))
    results = {name: summarise([r for r in runs if r["profile"] == name]) for name in PROFILES}
    hashes = {
        f"{r['profile']}/{r['seed']}": {k: r["scores"][k] for k in ("packet_sha256", "truth_sha256", "truth_commitment")} for r in runs
    }
    document = {
        "note": "Software verification on public development seeds. Not evidence about reasoning ability.",
        "seeds": list(SEEDS),
        "profiles": PROFILES,
        "results": results,
        "worlds": hashes,
    }
    timings = {
        f"{r['profile']}/{r['seed']}": {
            name: {k: entry[k] for k in ("outcome", "cpu_ms", "wall_ms", "max_rss_kib")} for name, entry in r["run"].items()
        }
        for r in runs
    }
    for name, content in (("results.json", document), ("timings.json", timings)):
        (args.out / name).write_bytes((json.dumps(content, indent=1) + "\n").encode())
    (args.out / "tables.md").write_bytes(tables(results).encode())
    print(f"{len(runs)} worlds, {len(runs) * len(SYSTEMS)} runs")
    print(dict(Counter(entry["outcome"] for r in runs for entry in r["run"].values())))
    return 0


if __name__ == "__main__":
    sys.exit(main())
