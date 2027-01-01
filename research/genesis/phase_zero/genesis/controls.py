"""How much can be guessed without fitting any rule? python -m genesis.controls --out FILE

Generates public development worlds and tries to predict the hidden labels from shortcuts.
0.5 is chance for every AUC below. Uses only names that also exist at commit 01173ca, so
the same file can be copied there to measure the original generator.

All predictors and seeds were fixed before the first run. Every predictor is reported.
"""

import argparse
import json
import math
from collections import Counter
from itertools import combinations
from multiprocessing import Pool
from pathlib import Path

from .generator.drbg import DRBG
from .generator.world import generate

TRAIN, TEST = range(1001, 1151), range(1151, 1301)
RESAMPLES = 200


def _law_features(packet, law, position, reach):
    rows = [r for r in packet["records"] if r["law"] == law["id"]]
    ids = [int(r["id"][1:]) for r in rows]
    groups = {}
    for r in rows:
        groups.setdefault(tuple(r["inputs"]), []).append(r)
    pairs = [pair for group in groups.values() for pair in combinations(group, 2)]
    clash = sum(abs(a["value"] - b["value"]) > a["tolerance"] + b["tolerance"] for a, b in pairs)
    values = [r["value"] for r in rows]
    mean = sum(values) / len(values)
    metadata = {
        "arity": law["arity"],
        "law position": position,
        "records": len(rows),
        "distinct inputs": len(groups),
        "inputs seen once": sum(len(g) == 1 for g in groups.values()),
        "inputs seen 3+ times": sum(len(g) > 2 for g in groups.values()),
        "largest replicate group": max(map(len, groups.values())),
        "replicate pairs": len(pairs),
        "share with tolerance": sum(r["tolerance"] for r in rows) / len(rows),
        "mean record position": sum(ids) / len(ids),
        "spread of record positions": max(ids) - min(ids),
        "claims resting on it": reach["claims"].get(law["id"], 0),
        "readings of it": reach["readings"].get(law["id"], 0),
    }
    values_only = {
        "clashing replicate pairs": clash,
        "agreeing replicate pairs": len(pairs) - clash,
        "distinct values": len(set(values)),
        "value range": max(values) - min(values),
        "largest value": max(map(abs, values)),
        "value variance": sum((v - mean) ** 2 for v in values) / len(values),
        "distinct values per input": len(set(values)) / len(groups),
        "negative values": sum(v < 0 for v in values) / len(values),
    }
    return metadata, values_only


def world_rows(n):
    """One entry per law, record and claim: features from the packet, labels from the truth."""
    packet, truth = generate(f"dev:{n}")
    ref = truth["reference"]
    law_of = {r["id"]: r["law"] for r in packet["records"]}
    parents = {c["id"]: c["derived_from"] for c in packet["claims"]}
    roots, depth = {}, {}

    def visit(ref_id):
        if ref_id not in parents:
            return {ref_id}, 0
        if ref_id not in roots:
            below = [visit(p) for p in parents[ref_id]]
            roots[ref_id], depth[ref_id] = set().union(*(b[0] for b in below)), 1 + max(b[1] for b in below)
        return roots[ref_id], depth[ref_id]

    for cid in parents:
        visit(cid)
    mentioned = Counter(m for c in packet["claims"] for m in c["mentions"])
    reach = {
        "claims": Counter(law for s in roots.values() for law in {law_of[r] for r in s}),
        "readings": Counter(law_of[p] for ps in parents.values() for p in ps if p in law_of),
    }
    used = Counter(r for s in roots.values() for r in s)

    is_open = {lid: law["status"] == "underdetermined" for lid, law in ref["laws"].items()}
    faults = Counter(law_of[rid] for rid, h in truth["hidden_records"].items() if h["injected"])
    laws = []
    for position, law in enumerate(packet["laws"]):
        lid = law["id"]
        metadata, values = _law_features(packet, law, position, reach)
        others = [v for k, v in is_open.items() if k != lid]
        laws.append({
            "label": is_open[lid],
            "family": truth["hidden_laws"][lid]["rule"]["family"],
            "metadata": metadata,
            "values": values,
            # Not public. Shows whether categories are balanced or tied to faults.
            "hidden": {"other laws that are open": sum(others) / len(others), "injected faults": faults[lid]},
        })  # fmt: skip

    size = Counter(law_of.values())
    groups = {}
    for r in packet["records"]:
        groups.setdefault((r["law"], tuple(r["inputs"])), []).append(r)
    records = []
    for i, r in enumerate(packet["records"]):
        same = [o for o in groups[r["law"], tuple(r["inputs"])] if o is not r]
        records.append({
            "label": ref["records"][r["id"]] == "contradictory",
            "metadata": {
                "position": i, "tolerance": r["tolerance"], "records in its law": size[r["law"]],
                "replicates": len(same), "claims resting on it": used[r["id"]],
            },
            "values": {
                "clashing replicates": sum(abs(o["value"] - r["value"]) > o["tolerance"] + r["tolerance"] for o in same),
                "size of value": abs(r["value"]),
            },
        })  # fmt: skip

    asked = set(packet["queries"])
    claims = []
    for i, c in enumerate(packet["claims"]):
        if c["id"] in asked:
            claims.append({
                "label": ref["claims"][c["id"]]["status"] == "tainted",
                "metadata": {
                    "position": i, "parents": len(c["derived_from"]), "mentions": len(c["mentions"]),
                    "times mentioned": mentioned[c["id"]], "depth": depth[c["id"]], "sources": len(roots[c["id"]]),
                },
                "values": {"size of value": abs(c["value"])},
            })  # fmt: skip
    return {"world": n, "laws": laws, "records": records, "claims": claims}


def auc(scores, labels):
    """Chance that a positive outranks a negative, ties counted as half."""
    order = sorted(range(len(scores)), key=scores.__getitem__)
    rank_sum, i = 0.0, 0
    while i < len(order):
        j = i
        while j < len(order) and scores[order[j]] == scores[order[i]]:
            j += 1
        rank_sum += (i + j + 1) / 2 * sum(labels[k] for k in order[i:j])
        i = j
    positive = sum(labels)
    negative = len(labels) - positive
    return (rank_sum - positive * (positive + 1) / 2) / (positive * negative) if positive and negative else None


def auc_entry(by_world):
    """by_world: per world, a list of (score, label). The error comes from resampling worlds."""

    def pooled(worlds):
        flat = [item for world in worlds for item in world]
        return auc([s for s, _ in flat], [int(label) for _, label in flat])

    rng = DRBG("dev:controls-bootstrap")
    draws = [pooled([rng.choice(by_world) for _ in by_world]) for _ in range(RESAMPLES)]
    draws = [d for d in draws if d is not None]
    value = pooled(by_world)
    if value is None or len(draws) < 2:
        return {"auc": None, "se": None}
    mean = sum(draws) / len(draws)
    se = math.sqrt(sum((d - mean) ** 2 for d in draws) / (len(draws) - 1))
    return {"auc": round(value, 4), "se": round(se, 4)}


def _expand(row):
    return row + [a * b for i, a in enumerate(row) for b in row[i:]]


def fit(rows, labels, steps=400, rate=0.3, shrink=0.01):
    """Logistic regression on all features and their products. Returns a scoring function."""
    rows = [_expand(r) for r in rows]
    width, count = len(rows[0]), len(rows)
    means = [sum(r[j] for r in rows) / count for j in range(width)]
    scales = [math.sqrt(sum((r[j] - means[j]) ** 2 for r in rows) / count) or 1.0 for j in range(width)]
    data = [[(r[j] - means[j]) / scales[j] for j in range(width)] for r in rows]
    weights, bias = [0.0] * width, 0.0
    for step in range(steps):
        slope, lean = [0.0] * width, 0.0
        for r, label in zip(data, labels):
            z = bias + sum(map(float.__mul__, weights, r))
            miss = 1 / (1 + math.exp(-max(-30.0, min(30.0, z)))) - label
            lean += miss
            slope = [s + miss * v for s, v in zip(slope, r)]
        pace = rate / math.sqrt(1 + step / 50) / math.sqrt(width)
        bias -= pace * lean / count
        weights = [w - pace * (s / count + shrink * w) for w, s in zip(weights, slope)]

    def score(row):
        return bias + sum(w * (v - m) / s for w, v, m, s in zip(weights, _expand(row), means, scales))

    return score


def learned(train, test, kinds):
    """Train on one set of seeds, test on the other."""

    def features(item):
        return [float(item[kind][name]) for kind in kinds for name in sorted(item[kind])]

    items = [law for world in train for law in world["laws"]]
    score = fit([features(i) for i in items], [int(i["label"]) for i in items])
    scored = [[(score(features(law)), law["label"]) for law in world["laws"]] for world in test]
    flat = [pair for world in scored for pair in world]
    return {**auc_entry(scored), "accuracy": round(sum((s > 0) == label for s, label in flat) / len(flat), 4)}


def report(worlds):
    train, test = [w for w in worlds if w["world"] in TRAIN], [w for w in worlds if w["world"] in TEST]
    every_law = [law for w in worlds for law in w["laws"]]
    out = {
        "note": "Shortcut controls on public development worlds. Software verification only.",
        "train_seeds": [TRAIN[0], TRAIN[-1]],
        "test_seeds": [TEST[0], TEST[-1]],
        "single features: 0.5 is chance, far from 0.5 in either direction is a shortcut": {},
    }
    singles = out[next(k for k in out if k.startswith("single"))]
    for level in ("laws", "records", "claims"):
        singles[level] = {
            kind: {
                name: auc_entry([[(item[kind][name], item["label"]) for item in w[level]] for w in worlds])
                for name in sorted(worlds[0][level][0][kind])
            }
            for kind in ("metadata", "values", "hidden")
            if kind in worlds[0][level][0]
        }
    families = sorted({law["family"] for law in every_law})
    singles["law values within one hidden family"] = {
        family: {
            name: auc_entry([[(i["values"][name], i["label"]) for i in w["laws"] if i["family"] == family] for w in worlds])
            for name in sorted(worlds[0]["laws"][0]["values"])
        }
        for family in families
    }

    labels = [law["label"] for w in test for law in w["laws"]]
    majority = 2 * sum(law["label"] for w in train for law in w["laws"]) >= sum(len(w["laws"]) for w in train)
    rng = DRBG("dev:controls-coin")

    def accuracy(guesses):
        return round(sum(g == label for g, label in zip(guesses, labels)) / len(labels), 4)

    few = [law["metadata"]["distinct inputs"] <= 4 for w in test for law in w["laws"]]
    out["law status, held-out seeds"] = {
        "laws": len(labels),
        "underdetermined": sum(labels),
        "evidence-free: always the more common status": accuracy([majority] * len(labels)),
        "evidence-free: coin": accuracy([rng.below(2) == 1 for _ in labels]),
        "auditor's rule: four or fewer distinct inputs": accuracy(few),
        "learned from metadata": learned(train, test, ["metadata"]),
        "learned from value statistics": learned(train, test, ["values"]),
        "learned from both": learned(train, test, ["metadata", "values"]),
    }
    for name in ("distinct inputs", "records"):
        table = {str(label): Counter(law["metadata"][name] for law in every_law if law["label"] == label) for label in (True, False)}
        out[f"{name} by status"] = {
            "underdetermined": {str(k): v for k, v in sorted(table["True"].items())},
            "determined": {str(k): v for k, v in sorted(table["False"].items())},
        }
    shares = Counter(sum(law["label"] for law in w["laws"]) for w in worlds)
    out["worlds by number of underdetermined laws"] = {str(k): v for k, v in sorted(shares.items())}
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(prog="genesis.controls")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--jobs", type=int, default=None)
    args = parser.parse_args(argv)
    with Pool(args.jobs) as pool:
        worlds = pool.map(world_rows, [*TRAIN, *TEST], chunksize=1)
    result = report(worlds)
    args.out.write_bytes((json.dumps(result, indent=1) + "\n").encode())
    print(json.dumps(result["law status, held-out seeds"], indent=1))


if __name__ == "__main__":
    main()
