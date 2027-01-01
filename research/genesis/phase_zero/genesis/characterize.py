"""Runs every difficulty profile through the real pipeline: python -m genesis.characterize --out DIR

Software verification only. This shows where the harness is easy, hard or uninformative.
It must not be used to pick the profile on which some system looks best, so every profile,
seed and system is reported, whatever the outcome.

What is written, and what follows from what:

  records.jsonl       One line per world: the evaluator's scores for it, unchanged, and the
                      reproducible part of the runner's manifest. Reproducible byte for byte.
  measurements.jsonl  Wall time, CPU time and memory of every run. Differs between machines.
  results.json        Totals per profile, computed from records.jsonl and from nothing else.
  tables.md           The same totals as tables, computed from results.json.

  python -m genesis.characterize --rebuild RECORDS --out DIR   computes the last two again
  python -m genesis.characterize --verify DIR                  checks that they still follow
"""

import argparse
import json
import subprocess
import sys
import tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .contract.codec import dumps, sha256
from .contract.packet import SYSTEMS, WORK_KINDS
from .private.config import DIFFICULTY, PROFILES

SEEDS = range(1, 11)
NOTE = "Software verification on public development seeds. Not evidence about reasoning ability."

# The runner's entry for one system, divided into what is reproducible and what was measured.
RECORDED = ("outcome", "exit", "answer_sha256", "stderr_sha256", "stdin_sha256")
MEASURED = ("wall_ms", "cpu_ms", "max_rss_kib")
DERIVED = ("results.json", "tables.md")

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
# (better, worse) candidates, and what differs between the two.
COMPARISONS = {
    ("graph_degree", "graph"): "adds uniform edge weights, so only how many replicates a record has counts",
    ("rhizome", "graph_degree"): "adds edge types: contested edges weigh 90 instead of 10",
    ("rhizome", "rhizome_shuffled"): "puts the same weights on the right edges instead of random ones",
    ("rhizome", "graph"): "all of the above together",
    ("table_conflict", "table"): "searches laws whose rows clash first, and pays one traversal unit per pair of rows compared",
    ("rhizome", "table_conflict"): "the candidate against the strongest conventional baseline; these two differ in many things at once",
}


def _call(*args, allowed=(0,)):
    done = subprocess.run([sys.executable, "-m", *map(str, args)], capture_output=True, text=True)
    if done.returncode not in allowed:
        raise RuntimeError(f"{args}: exit {done.returncode}\n{done.stdout}{done.stderr}")
    return done.stdout


def run_one(job):
    """One world through generator, runner and evaluator: what the evaluator wrote, unchanged."""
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
            "scores": json.loads((base / "report/scores.json").read_bytes()),
            "runtime": json.loads((base / "report/runtime.json").read_bytes()),
        }


def split(run):
    """One world -> (record, measurement): what is reproducible, and what the machine measured."""
    manifest = run["runtime"]["run"]
    record = {
        "profile": run["profile"],
        "seed": run["seed"],
        "scores": run["scores"],
        "run": {
            "limits": manifest["limits"],
            "staged_code_sha256": manifest["staged_code_sha256"],
            "systems": {name: {key: entry[key] for key in RECORDED} for name, entry in manifest["systems"].items()},
        },
    }
    measurement = {
        "profile": run["profile"],
        "seed": run["seed"],
        "python": run["runtime"]["python"],
        "platform": run["runtime"]["platform"],
        "systems": {name: {key: entry[key] for key in MEASURED} for name, entry in manifest["systems"].items()},
    }
    return record, measurement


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
    """Totals over worlds. Reads each world's scores and nothing else, so records suffice."""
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
                    "allowed": sum(run["scores"]["allowances"][kind] for run in runs),
                }
                for kind in WORK_KINDS
            },
        }
    return {"systems": systems, "comparisons": {f"{a} vs {b}": _compare(runs, a, b) for a, b in COMPARISONS}}


def _cell(metric):
    return "n/a" if metric["value"] is None else f"{metric['value']:.3f}"


def tables(results, seeds=SEEDS):
    """Markdown: one block per profile, then the paired comparisons."""
    groups = {"baseline": "baseline"} | {name: group for group, items in DIFFICULTY.items() for name in items}
    lines = [
        "<!-- Written by genesis.characterize. Do not edit by hand. -->",
        f"Pooled over dev seeds {', '.join(map(str, seeds))}. Work is self-reported, in thousands of units for inference.",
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


def _records(content):
    """The lines of records.jsonl. ValueError unless each is one canonical record of a distinct world."""
    records, seen = [], set()
    for number, line in enumerate(content.splitlines(keepends=True), 1):
        try:
            record = json.loads(line)
            world = (record["profile"], record["seed"])
            if not isinstance(world[0], str) or type(world[1]) is not int:
                raise TypeError("the profile must be a name and the seed a whole number")
            named = record["scores"]["config"]["profile"]
            canonical = dumps(record)
        except (ValueError, KeyError, TypeError) as exc:
            raise ValueError(f"records line {number}: not a record ({type(exc).__name__}: {exc})") from exc
        if canonical != line:
            raise ValueError(f"records line {number}: not canonical JSON")
        if world[0] not in PROFILES or named != world[0]:
            raise ValueError(f"records line {number}: filed under {world[0]!r} but scored with the settings of {named!r}")
        if world in seen:
            raise ValueError(f"records line {number}: world {world} appears twice")
        seen.add(world)
        records.append(record)
    if not records:
        raise ValueError("no records")
    return records


def aggregate(content):
    """records.jsonl as bytes -> (results.json, tables.md) as bytes. Reads nothing else."""
    records = _records(content)
    by_profile = {}
    for record in records:
        by_profile.setdefault(record["profile"], []).append(record)
    try:
        results = {name: summarise(runs) for name, runs in by_profile.items()}
        profiles = {
            name: {
                "seeds": [run["seed"] for run in runs],
                "config_sha256": sorted({run["scores"]["config"]["sha256"] for run in runs}),
            }
            for name, runs in by_profile.items()
        }
        document = {
            "note": NOTE,
            "records_sha256": sha256(content),
            "worlds": len(records),
            "modes": sorted({record["scores"]["mode"] for record in records}),
            "staged_code_sha256": sorted({record["run"]["staged_code_sha256"] for record in records}),
            "profiles": profiles,
            "results": results,
        }
        seeds = sorted({record["seed"] for record in records})
        return (json.dumps(document, indent=1) + "\n").encode("ascii"), tables(results, seeds).encode("ascii")
    except (KeyError, TypeError, AttributeError) as exc:
        raise ValueError(f"records do not have the expected shape ({type(exc).__name__}: {exc})") from exc


def write_reports(runs, out):
    """All four files into the new directory out. runs: what run_one returned, in order."""
    pairs = [split(run) for run in runs]
    records = b"".join(dumps(record) for record, _ in pairs)
    files = dict(zip(DERIVED, aggregate(records)))
    files["records.jsonl"] = records
    files["measurements.jsonl"] = b"".join(dumps(measurement) for _, measurement in pairs)
    out.mkdir(parents=True, exist_ok=False)
    for name, content in files.items():
        (out / name).write_bytes(content)


def rebuild(records_path, out_dir):
    """results.json and tables.md into the new directory out_dir, from the records alone."""
    files = dict(zip(DERIVED, aggregate(Path(records_path).read_bytes())))
    Path(out_dir).mkdir(parents=True, exist_ok=False)
    for name, content in files.items():
        (Path(out_dir) / name).write_bytes(content)


def verify(folder):
    """Number of worlds. ValueError unless the folder's totals follow from its records, byte for byte."""
    folder = Path(folder)
    content = (folder / "records.jsonl").read_bytes()
    for name, expected in zip(DERIVED, aggregate(content)):
        if (folder / name).read_bytes() != expected:
            raise ValueError(f"{name} does not follow from records.jsonl")
    records = _records(content)
    measured = folder / "measurements.jsonl"
    if measured.exists():  # not reproducible, so only checked for describing the same runs
        try:
            lines = [json.loads(line) for line in measured.read_bytes().splitlines()]
            runs = [(m["profile"], m["seed"], sorted(m["systems"])) for m in lines]
        except (ValueError, KeyError, TypeError) as exc:
            raise ValueError(f"measurements.jsonl: not measurements ({type(exc).__name__}: {exc})") from exc
        if runs != [(r["profile"], r["seed"], sorted(r["run"]["systems"])) for r in records]:
            raise ValueError("measurements.jsonl describes other runs than records.jsonl")
    return len(records)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="genesis.characterize")
    parser.add_argument("--out", type=Path, help="new directory")
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--rebuild", type=Path, metavar="RECORDS", help="write results.json and tables.md from these records")
    parser.add_argument("--verify", type=Path, metavar="DIR", help="check that a directory's totals follow from its records")
    args = parser.parse_args(argv)
    if args.verify is not None:
        if args.out is not None or args.rebuild is not None:
            parser.error("--verify takes no other option")
        try:
            worlds = verify(args.verify)
        except (ValueError, OSError) as exc:
            print(f"verification failed: {exc}", file=sys.stderr)
            return 1
        print(f"{worlds} worlds: results.json and tables.md follow from records.jsonl")
        return 0
    if args.out is None:
        parser.error("--out is required")
    if args.out.exists():
        parser.error(f"--out must be a new directory: {args.out}")
    if args.rebuild is not None:
        try:
            rebuild(args.rebuild, args.out)
        except (ValueError, OSError) as exc:
            print(f"rebuilding failed: {exc}", file=sys.stderr)
            return 1
        return 0

    jobs = [(profile, seed) for profile in PROFILES for seed in SEEDS]
    with ThreadPoolExecutor(args.jobs) as pool:
        runs = list(pool.map(run_one, jobs))
    write_reports(runs, args.out)
    print(f"{len(runs)} worlds, {len(runs) * len(SYSTEMS)} runs")
    print(dict(Counter(entry["outcome"] for r in runs for entry in r["runtime"]["run"]["systems"].values())))
    return 0


if __name__ == "__main__":
    sys.exit(main())
