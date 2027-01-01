"""Synthetic analysis checks. These never launch an investigator or generate a world."""

import json
import unittest
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory

from .analysis import ALL, MATCHED, ROUNDS, STOCK, STREAM, STRESS, compare, coverage, load, report


def fixture(directory):
    rows, costs, updates, times = [], [], [], []
    common = dict(n=4, wrong=0, inference=0, traversal=0, limit_inference=8,
                  limit_traversal=10, answer_hash="answer")
    timing = dict(cpu_ns=50, wall_ns=60, setup_ns=10, preprocess_ns=5, rss_kib=500)
    cases = [(p, 0) for p in STOCK] + [(p, cap) for p in STRESS for cap in (25, 50, 75)]
    for profile, cap in cases:
        for policy in MATCHED if cap else ALL:
            key = dict(seed=1, profile=profile, cap=cap, policy=policy)
            count = 0 if profile == "nothing" else 4
            rows.append(dict(key, **common, q=count, unresolved=4-count, laws=count, nlaws=4,
                             records=count, nrecords=4, exact=count, invalid=0, predictions=5,
                             replayed=profile == "baseline" and cap in (0, 50), packet_hash=profile,
                             tp=0, flagged=0, positives=0, determined=0, ndetermined=0))
            costs.append(dict(key, **timing, solve_ns=30))
    for cap in (25, 100):
        for step, kind in enumerate(("initial", *ROUNDS)):
            for policy in STREAM:
                key = dict(seed=1, step=step, policy=policy, cap=cap)
                row = dict(key, **common, q=4, eligible=4, withdrawn=0, restored=0, missing=0,
                           inconsistent=0, suspended=0, steps=6, kind=kind, trial_hash=kind)
                row["inference"] = 1 if step and policy.endswith("1") else 5
                updates.append(row)
                times.append(dict(key, **timing))
    for file, data in (("records", rows), ("measurements", reversed(costs)),
                       ("stream", updates), ("stream_measurements", times)):
        (directory / f"{file}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in data))


class AnalysisTests(unittest.TestCase):
    def test_clusters_and_equal_packet_weights(self):
        cases = [
            {"x": dict(seed=s, q=a, n=n), "y": dict(seed=s, q=b, n=n)}
            for s, a, b, n in ((1, 1, 0, 1), (1, 0, 100, 100), (2, 3, 1, 4))
        ]
        effect, wins, cells = compare(cases, "x", "y")
        self.assertEqual(effect, Fraction(1, 6))
        self.assertEqual(wins, 1)
        self.assertEqual(cells, ("+16.67", "[+0.00, +50.00]", "2/0/1", "1/1/0"))
        self.assertEqual(coverage([dict(q=0, n=0)]), "")

    def test_interaction_and_pooled_costs(self):
        paired = [
            {p: dict(seed=2, q=q, n=8, cpu_ns=ns)
             for p, q, ns in (("000", 0, 0), ("010", 2, 0), ("100", 3, 0), ("110", 4, 0))}
        ]
        self.assertEqual(compare(paired, "110", "100", interaction=True)[0], Fraction(-1, 8))
        self.assertIsNone(compare(paired, "110", "100", metric="cpu_ns")[0])
        costs = [{"x": dict(seed=1, cpu_ns=x), "y": dict(seed=1, cpu_ns=y)}
                 for x, y in ((2, 1), (3, 9))]
        self.assertEqual(compare(costs, "x", "y", metric="cpu_ns")[0], Fraction(1, 2))

    def test_debug_report_and_separate_initialization(self):
        with TemporaryDirectory() as temp:
            path = Path(temp)
            fixture(path)
            result = report(path, [1])
            self.assertIn("Debug sample only", result)
            self.assertIn("| Validity checks | Yes |", result)
            self.assertIn("| Pursue 111 as a package | No |", result)
            self.assertIn("| Full edits | 111 − 110 | Checks saved % | +80.00 |", result)
            self.assertIn("| 111 | 110 | 0 |", result)

    def test_reject_unmatched_panels_and_duplicate_or_missing_timings(self):
        with TemporaryDirectory() as temp:
            path = Path(temp)
            fixture(path)
            for name, problem in (("stream", "unpaired stream step"), ("records", "static grid")):
                for file in (name, "stream_measurements" if name == "stream" else "measurements"):
                    data = path / f"{file}.jsonl"
                    lines = data.read_text().splitlines(True)
                    # The fixture reverses the order of static measurement rows.
                    lines.pop(-1 if file == "measurements" else 0)
                    data.write_text("".join(lines))
                with self.assertRaisesRegex(ValueError, problem):
                    load(path, [1])
                fixture(path)
            timing = path / "measurements.jsonl"
            original = timing.read_text()
            timing.write_text(original + original)
            with self.assertRaisesRegex(ValueError, "duplicate key"):
                load(path, [1])
            timing.write_text("")
            with self.assertRaisesRegex(ValueError, "unpaired measurements"):
                load(path, [1])
