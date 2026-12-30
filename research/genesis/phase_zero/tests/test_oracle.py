"""The oracle checked against answers worked out by hand and against a joint brute force."""

import itertools
import unittest

from genesis.contract.families import DOMAINS, enumerate_family, families_for, predict
from genesis.oracle.version_space import analyse, claim_label, claim_roots, version_space

from .support import dev_world, line_world, packet, record, silent_world, split_world


class HandFixtures(unittest.TestCase):
    def test_line_world(self):
        world = line_world()
        self.assertEqual(
            set(version_space(1, world["records"])), {("affine", (2, 1)), ("quadratic", (0, 2, 1))}
        )
        ref = analyse(world)
        self.assertEqual(ref["laws"]["L01"]["status"], "determined")
        self.assertEqual(ref["laws"]["L01"]["equivalence_classes"], 1)
        expected = {r["id"]: "consistent" for r in world["records"]} | {"R012": "contradictory"}
        self.assertEqual(ref["records"], expected)
        self.assertEqual(ref["claims"]["C004"], {"status": "sound", "sources": ["R001", "R011"]})
        self.assertEqual(ref["claims"]["C005"], {"status": "tainted", "sources": ["R001", "R011", "R012"]})

    def test_silent_world_count_by_hand(self):
        # b=5: 13 lines; c=5: 7*13 parabolas; b=5 needs m>=6: 5+6+7+8+9+10; low=5: 9*21 steps.
        ref = analyse(silent_world())
        self.assertEqual(ref["laws"]["L01"]["admissible_rules"], 13 + 91 + 45 + 189)
        self.assertEqual(ref["laws"]["L01"]["status"], "underdetermined")
        self.assertIsNone(ref["laws"]["L01"]["rule"])
        self.assertEqual(set(ref["records"].values()), {"consistent"})

    def test_split_world(self):
        # f(0)=5 as above; f(0)=9 allows m=10 and m=11 only: 9+10 modular rules.
        ref = analyse(split_world())
        self.assertEqual(ref["laws"]["L01"]["admissible_rules"], 338 + (13 + 91 + 19 + 189))
        self.assertEqual(set(ref["records"].values()), {"undetermined"})
        self.assertEqual(ref["claims"]["C004"]["status"], "indeterminate")
        self.assertEqual(ref["claims"]["C005"]["status"], "tainted")

    def test_two_input_law_pins_the_gate(self):
        """5x when y >= 3, else -5x, read exactly on the full grid: the rule is unique.

        A plane agreeing on 34 of 36 points must agree on whole rows with opposite
        slopes, which is impossible; moving t or a slope changes at least 5 points.
        """
        grid = itertools.product(range(6), range(6))
        rows = [record(i, "L01", [x, y], 5 * x if y >= 3 else -5 * x) for i, (x, y) in enumerate(grid, 1)]
        self.assertEqual(set(version_space(2, rows)), {("gated", (3, 5, -5))})

    def test_impossible_evidence_is_an_error_not_an_answer(self):
        rows = [record(i, "L01", [0], v) for i, v in enumerate((1, 1, 1, 5, 5, 5), 1)]
        with self.assertRaises(ValueError):
            analyse(packet({"L01": 1}, rows))

    def test_fault_bound_is_inclusive(self):
        rows = [record(i, "L01", [0], v) for i, v in enumerate((1, 1, 1, 5, 5), 1)]
        ref = analyse(packet({"L01": 1}, rows))
        self.assertEqual([ref["records"][f"R00{i}"] for i in range(1, 6)], ["consistent"] * 3 + ["contradictory"] * 2)


class IndependentRecount(unittest.TestCase):
    def test_version_space_against_prediction_tables(self):
        """Same question, different method: look values up in precomputed tables, no early exit."""
        points = {a: list(itertools.product(*(range(lo, hi + 1) for lo, hi in DOMAINS[a]))) for a in (1, 2)}
        tables = {
            arity: {
                (f, p): {pt: predict(f, p, pt) for pt in points[arity]}
                for f in families_for(arity)
                for p in enumerate_family(f)
            }
            for arity in (1, 2)
        }
        world = dev_world(2)[0]
        for law in world["laws"]:
            rows = [r for r in world["records"] if r["law"] == law["id"]]
            expected = {}
            for rule, table in tables[law["arity"]].items():
                misses = frozenset(
                    r["id"] for r in rows
                    if not r["value"] - r["tolerance"] <= table[tuple(r["inputs"])] <= r["value"] + r["tolerance"]
                )  # fmt: skip
                if len(misses) <= 2:
                    expected[rule] = misses
            self.assertEqual(version_space(law["arity"], rows), expected)

    def test_claim_labels_against_every_joint_choice(self):
        """The per-law shortcut must equal enumerating all combinations of rules."""
        spaces = {
            "L01": {1: frozenset(), 2: frozenset({"R001"})},
            "L02": {1: frozenset({"R003"}), 2: frozenset({"R004"})},
            "L03": {1: frozenset({"R005"})},
        }
        law_of = {"R001": "L01", "R002": "L01", "R003": "L02", "R004": "L02", "R005": "L03", "R006": "L03"}
        for size in range(1, 7):
            for roots in map(frozenset, itertools.combinations(law_of, size)):
                joint = [
                    any(misses & roots for misses in choice)
                    for choice in itertools.product(*(s.values() for s in spaces.values()))
                ]
                expected = "tainted" if all(joint) else "indeterminate" if any(joint) else "sound"
                self.assertEqual(claim_label(roots, law_of, spaces), expected, sorted(roots))

    def test_mentions_are_not_sources(self):
        world = line_world()
        self.assertIn("C003", world["claims"][3]["mentions"])
        self.assertNotIn("R012", claim_roots(world)["C004"])


if __name__ == "__main__":
    unittest.main()
