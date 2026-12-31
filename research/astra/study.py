"""Generate only preregistered public cases. Run every system cold under Phase Zero isolation."""

import csv
import json
import platform
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from genesis.contract.codec import dumps, loads, sha256
from genesis.contract.packet import SYSTEMS, validate_packet
from genesis.evaluator.score import score
from genesis.generator.world import generate
from genesis.private.config import make_config
from genesis.private.truth import check_truth
from genesis.runner.sandbox import LIMITS, investigator_files, run_isolated

from .solver import POLICIES, UNKNOWN

STRESS = ("baseline", "faults-none", "faults-max", "open-common", "chains-deep")
STOCK = ("baseline", "inference-1", "traversal-2", "nothing")
PROFILES = STRESS + STOCK[1:]
RESOURCES = ("cpu_ms", "wall_ms", "max_rss_kib")


def staging():
    original = investigator_files()
    candidate = {k: v for k, v in original.items() if "/investigators/" not in k}
    candidate["solver.py"] = Path(__file__).with_name("solver.py").read_text(encoding="utf-8")
    return original, candidate


def assess(packet, truth, result, require_full):
    """Verify against the supplied independent oracle, including witnesses and chains."""
    output = result["stdout"]
    scored = score(packet, truth, output, result["stderr"], result["outcome"])
    if not scored["valid"]:
        raise ValueError(scored["problem"])
    given = loads(output)
    counts = {}
    metrics = {
        "laws": scored["rule_recovery"]["accuracy"],
        "records": scored["conflict_detection"]["label_accuracy"],
        "claims": scored["traceability"]["claim_status_accuracy"],
    }
    for part, metric in metrics.items():
        resolved = sum((v if part == "records" else v["status"]) != UNKNOWN
                       for v in given[part].values())
        if metric["num"] != resolved or (require_full and resolved != metric["den"]):
            raise ValueError((part, metric, resolved))
        counts[part] = resolved
        counts[f"total_{part}"] = metric["den"]
    trace = scored["traceability"]
    counts["traces"] = trace["exact"]["num"]
    if counts["traces"] != sum(bool(c["sources"]) for c in given["claims"].values()):
        raise ValueError("partial or incorrect source set or invalid path")
    if any(c["status"] != UNKNOWN and not c["sources"] for c in given["claims"].values()):
        raise ValueError("decision without a complete trace")
    for label in ("sound", "tainted", "indeterminate"):
        counts[label] = sum(c["status"] == label for c in given["claims"].values())
        counts[f"total_{label}"] = sum(c["status"] == label for c in truth["reference"]["claims"].values())
    return {**counts, **given["work"]}


def run_case(task):
    seed, profile = task
    packet, truth = generate(f"dev:{seed}", make_config(profile))
    original = dumps(packet)
    packet, truth = check_truth(original, dumps(truth))
    controls, candidates = staging()
    caps = ([100] if profile in STOCK else []) + ([25, 50, 75] if profile in STRESS else [])
    rows = []
    for cap in caps:
        trial = packet
        if cap != 100:
            limits = {**packet["limits"], "inference": len(packet["records"]) * cap // 100}
            trial = validate_packet({**packet, "limits": limits})
        data = dumps(trial)
        systems = SYSTEMS + POLICIES
        offset = (seed + PROFILES.index(profile)) % len(systems)
        for name in systems[offset:] + systems[:offset]:
            module, files = ("genesis.investigators", controls) if name in SYSTEMS else ("solver", candidates)
            result = run_isolated(data, module, [name], files)
            row = dict(seed=seed, profile=profile, cap="stock" if cap == 100 else str(cap),
                       policy=name, packet_sha256=sha256(data), answer_sha256=sha256(result["stdout"]),
                       inference_limit=trial["limits"]["inference"], traversal_limit=trial["limits"]["traversal"])
            try:
                row.update(assess(trial, truth, result, profile == "baseline" and cap == 100))
                if name in POLICIES:
                    replay = run_isolated(data, module, [name], files)
                    if replay["outcome"] != "ok" or replay["stdout"] != result["stdout"]:
                        raise ValueError("replay failed")
                row.update({k: result[k] for k in RESOURCES})
            except ValueError as exc:
                raise ValueError((row, result["stderr"], str(exc))) from exc
            rows.append(row)
    return rows


def main(directory):
    out = Path(directory)
    out.mkdir(parents=True, exist_ok=False)
    manifest = {
        "python": platform.python_version(), "machine": platform.machine(),
        "platform": platform.system(), "limits": LIMITS,
        "staging_sha256": dict(zip(("controls", "astra"), (sha256(dumps(f)) for f in staging()))),
    }
    (out / "run.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    jobs = [(seed, p) for seed in range(1, 11) for p in PROFILES]
    with (out / "results.csv").open("w", newline="", encoding="utf-8") as stream, \
            ProcessPoolExecutor(max_workers=2) as pool:
        for i, rows in enumerate(pool.map(run_case, jobs), 1):
            if i == 1:
                writer = csv.DictWriter(stream, fieldnames=rows[0].keys(), lineterminator="\n")
                writer.writeheader()
            writer.writerows(rows)
            stream.flush()
            print(f"{i}/{len(jobs)}", *jobs[i-1], flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
