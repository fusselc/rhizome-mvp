"""Deterministic unit checks, independent of the long, isolated development study."""

import unittest
from fractions import Fraction
from unittest.mock import patch

from genesis.contract.answer import validate_answer
from genesis.contract.families import FAMILIES, domain_points, enumerate_family, families_for, predict, signature
from genesis.contract.packet import PACKET_SCHEMA, task_for, validate_packet
from genesis.oracle.version_space import analyse

from .pilot import evaluate
from .solver import POLICIES, UNKNOWN, Bounds, Index, plan, scrambled, solve


def example(inference=3, traversal=4):
    # R001 and R002 each have support, but cannot be true together.
    records = [
        dict(id=f"R{i:03d}", law="L01", inputs=[0], value=v, tolerance=0)
        for i, v in enumerate((0, 1, 0), 1)
    ]
    claims = [
        dict(id=f"C{i:03d}", op="reading", derived_from=[r["id"]], mentions=[], value=r["value"])
        for i, r in enumerate(records, 1)
    ]
    claims.append(dict(id="C004", op="sum", derived_from=["C001", "C002"], mentions=["C003"], value=1))
    return validate_packet(dict(
        schema=PACKET_SCHEMA, task=task_for(["affine"]), laws=[dict(id="L01", arity=1)],
        limits=dict(inference=inference, traversal=traversal), records=records, claims=claims,
        queries=["C004"],
    ))


class EvidenceTests(unittest.TestCase):
    def test_index_against_scalar_predictions(self):
        for arity in (1, 2):
            index = Index(arity, FAMILIES)
            expected = {signature(f, p) for f in families_for(arity) for p in enumerate_family(f)}
            self.assertEqual({signature(*rule) for rule in index.rules}, expected)
            self.assertEqual(len(index.rules), len(expected))
            for point in domain_points(arity):
                column = [predict(f, p, point) for f, p in index.rules]
                for y, tol in ((min(column), 0), (max(column), 1), (0, 1), (-7, 0), (999, 0), (0, 10**9)):
                    actual = index.match(dict(inputs=point, value=y, tolerance=tol))
                    scalar = sum(1 << i for i, value in enumerate(column) if abs(y - value) <= tol)
                    self.assertEqual(actual, scalar)

    def test_equivalent_across_families(self):
        index = Index(1, ("affine", "quadratic"))
        state = Bounds(index, range(10))
        for x in range(10):
            state.read(dict(id=x, inputs=[x], value=2*x+3, tolerance=0))
        self.assertEqual(state.law()["status"], "determined")
        self.assertEqual(state.outer.bit_count(), 1)

    def test_partial_bounds_at_every_step(self):
        index = Index(1, ("affine",))
        rows = [dict(id=x, inputs=[x], value=y, tolerance=t)
                for x, (y, t) in enumerate(((1, 0), (2, 1), (4, 0), (90, 0), (5, 0)))]
        state = Bounds(index, range(len(rows)))
        misses = [0] * len(index.rules)
        for row in rows:
            state.read(row)
            for i, (family, params) in enumerate(index.rules):
                misses[i] += abs(predict(family, params, row["inputs"]) - row["value"]) > row["tolerance"]
            for k in (0, 1, 2):
                self.assertEqual(state.levels[k], sum(1 << i for i, n in enumerate(misses) if n <= k))
            self.assertEqual(state.inner, sum(1 << i for i, n in enumerate(misses) if n + len(state.unread) <= 2))

    def test_joint_contradiction_and_irrelevant_mention(self):
        packet = example()
        reference = analyse(packet)
        for policy in POLICIES:
            with self.subTest(policy=policy):
                ans = validate_answer(packet, solve(packet, policy))
                self.assertEqual(ans["records"], reference["records"])
                self.assertEqual(set(ans["records"].values()), {"undetermined"})
                query = ans["claims"]["C004"]
                self.assertEqual(query["status"], "tainted")
                self.assertEqual(query["sources"], {"R001": ["C004", "C001", "R001"],
                                                    "R002": ["C004", "C002", "R002"]})
                self.assertEqual(ans["work"], packet["limits"])

    def test_partial_proof_and_output_ablation(self):
        packet = example(inference=2)
        frontier = solve(packet, "frontier")
        masked = solve(packet, "masked")
        self.assertEqual(frontier["work"], masked["work"])
        self.assertEqual(frontier["claims"]["C004"]["status"], "tainted")
        self.assertEqual(masked["claims"]["C004"]["status"], UNKNOWN)
        self.assertEqual(solve(packet, "adaptive")["work"]["inference"], 0)

    def test_zero_and_interrupted_traces(self):
        for policy in POLICIES:
            ans = solve(example(0, 0), policy)
            self.assertEqual(set(ans["records"].values()), {UNKNOWN})
            self.assertEqual(ans["laws"]["L01"], {"status": UNKNOWN})
            self.assertEqual(ans["work"], {"inference": 0, "traversal": 0})
            for limit in (0, 1, 2, 3):
                ans = solve(example(3, limit), policy)
                self.assertEqual(ans["claims"]["C004"], {"status": UNKNOWN, "sources": {}})
                self.assertEqual(ans["work"]["traversal"], limit)

    def test_real_group_lookup_count(self):
        method = Index.match
        for policy in POLICIES:
            for cap in range(4):
                with patch.object(Index, "match", autospec=True, side_effect=method) as calls:
                    ans = solve(example(cap), policy)
                    self.assertEqual(calls.call_count, ans["work"]["inference"])
                    self.assertLessEqual(calls.call_count, cap)

    def test_exact_plan_and_permutation(self):
        groups = {"a": {"A", "B"}, "b": {"B", "C"}, "c": {"C"}}
        self.assertEqual(plan(dict(A=3, B=4, C=4), groups, 8), {"B", "C"})
        self.assertEqual(plan(dict(A=3, B=4, C=4), groups, 0), set())
        moved = scrambled(groups, "ABC")
        self.assertNotEqual(groups, moved)
        self.assertEqual([len(g) for g in groups.values()], [len(g) for g in moved.values()])
        self.assertEqual(len(moved["a"] & moved["b"]), 1)

    def test_original_pilot(self):
        rows = list(evaluate())
        self.assertEqual(len(rows), 90)
        case = [r for r in rows if r["origin"] == "bohr_copenhagen" and r["year"] == 1964 and r["steps"] == 1]
        self.assertEqual([Fraction(r["citation"]) for r in case], [Fraction(12, 17), Fraction(1, 2)])
        self.assertTrue(all(Fraction(r["citation"]) <= r["bfs_hit"] for r in rows))
