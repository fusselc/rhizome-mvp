"""A stronger shortcut probe: python -m reports.posthoc_probe --out FILE

POST HOC. Added after the results of genesis.controls had been seen, because those showed
that value statistics carry more information within one rule family than on average. The
settings below were written before this probe was first run and were not changed after it.

Boosted depth-3 trees on the same public features, trained and tested on the same seeds as
genesis.controls. Unlike that module's logistic model, trees can pick up "large values
matter only in some situations" without being told the hidden family.
"""

import argparse
import json
import math
from multiprocessing import Pool
from pathlib import Path

from genesis.controls import TEST, TRAIN, auc_entry, world_rows

TREES, DEPTH, RATE, MIN_LEAF = 200, 3, 0.05, 20


def grow(rows, order, slope, curve, members, depth):
    """One regression tree. Leaves are Newton steps for the logistic loss."""
    g, h = sum(slope[i] for i in members), sum(curve[i] for i in members)
    best = (1e-9, None, None)
    if depth:
        inside = set(members)
        for j, column in enumerate(order):
            left_g = left_h = seen = 0
            ranked = [i for i in column if i in inside]
            for a, b in zip(ranked, ranked[1:]):
                left_g, left_h, seen = left_g + slope[a], left_h + curve[a], seen + 1
                if rows[a][j] == rows[b][j] or seen < MIN_LEAF or len(ranked) - seen < MIN_LEAF:
                    continue
                gain = left_g**2 / (left_h + 1) + (g - left_g) ** 2 / (h - left_h + 1) - g**2 / (h + 1)
                if gain > best[0]:
                    best = (gain, j, (rows[a][j] + rows[b][j]) / 2)
    _, j, cut = best
    if j is None:
        return g / (h + 1)
    low = [i for i in members if rows[i][j] <= cut]
    high = [i for i in members if rows[i][j] > cut]
    return j, cut, grow(rows, order, slope, curve, low, depth - 1), grow(rows, order, slope, curve, high, depth - 1)


def value_of(tree, row):
    while isinstance(tree, tuple):
        tree = tree[2] if row[tree[0]] <= tree[1] else tree[3]
    return tree


def fit(rows, labels):
    order = [sorted(range(len(rows)), key=lambda i: (rows[i][j], i)) for j in range(len(rows[0]))]
    share = sum(labels) / len(labels)
    start = math.log(share / (1 - share))
    total, trees = [start] * len(rows), []
    for _ in range(TREES):
        chance = [1 / (1 + math.exp(-t)) for t in total]
        slope = [y - p for y, p in zip(labels, chance)]
        curve = [p * (1 - p) for p in chance]
        tree = grow(rows, order, slope, curve, range(len(rows)), DEPTH)
        trees.append(tree)
        total = [t + RATE * value_of(tree, r) for t, r in zip(total, rows)]
    return lambda row: start + RATE * sum(value_of(t, row) for t in trees)


def probe(worlds, kinds):
    def features(law):
        return [float(law[kind][name]) for kind in kinds for name in sorted(law[kind])]

    train = [law for w in worlds if w["world"] in TRAIN for law in w["laws"]]
    score = fit([features(law) for law in train], [int(law["label"]) for law in train])
    scored = [[(score(features(law)), law) for law in w["laws"]] for w in worlds if w["world"] in TEST]

    def summary(keep):
        kept = [[(s, law["label"]) for s, law in world if keep(law)] for world in scored]
        flat = [pair for world in kept for pair in world]
        right = sum((s > 0) == label for s, label in flat)
        return {"laws": len(flat), **auc_entry(kept), "accuracy": round(right / len(flat), 4)}

    families = sorted({law["family"] for world in scored for _, law in world})
    return {
        "all laws": summary(lambda law: True),
        "by hidden family (not told to the model)": {f: summary(lambda law, f=f: law["family"] == f) for f in families},
    }


def main():
    parser = argparse.ArgumentParser(prog="reports.posthoc_probe")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    with Pool() as pool:
        worlds = pool.map(world_rows, [*TRAIN, *TEST], chunksize=1)
    result = {
        "note": "Post hoc shortcut probe on public development worlds. Software verification only.",
        "settings": {"trees": TREES, "depth": DEPTH, "rate": RATE, "min_leaf": MIN_LEAF},
        "metadata": probe(worlds, ["metadata"]),
        "value statistics": probe(worlds, ["values"]),
        "both": probe(worlds, ["metadata", "values"]),
    }
    args.out.write_bytes((json.dumps(result, indent=1) + "\n").encode())
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
