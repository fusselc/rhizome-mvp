"""Every candidate kernel must agree with the official oracle, event by event."""

import random
import unittest

from genesis.contract.families import signature
from genesis.contract.packet import MAX_FAULTS
from genesis.generator.world import generate

from ..kernels.consensus import Consensus
from ..kernels.counts import Counts
from ..kernels.space import positions, space_for
from ..kernels.sql import Sql
from .support import random_records, rec, reference, reference_touch


class Kernel:
    """Shared checks. Subclasses name the kernel."""

    make = None

    def filled(self, arity, records):
        kernel = self.make(arity)
        for r in records:
            kernel.add(r)
        return kernel

    def check(self, kernel, arity, records, k=2):
        status, rules, labels = kernel.report(k)
        self.assertEqual((status, labels), reference(arity, records, k))
        if status == "determined":
            self.assertEqual(len(rules), 1)
        elif status == "underdetermined":
            self.assertNotEqual(signature(*rules[0]), signature(*rules[1]))

    def test_line_with_noise_and_one_false_record(self):
        records = [rec(x + 1, [x], 2 * x + 1) for x in range(10)]
        records += [rec(11, [4], 10, 1), rec(12, [3], 20)]
        kernel = self.filled(1, records)
        status, rules, labels = kernel.report(2)
        self.assertEqual(status, "determined")
        self.assertEqual(labels["R012"], "contradictory")
        self.assertEqual(labels["R011"], "consistent")
        self.check(kernel, 1, records)

    def test_replicated_split_is_undetermined_but_taints_a_joint_claim(self):
        records = [rec(i + 1, [0], v) for i, v in enumerate((5, 5, 9, 9))]
        kernel = self.filled(1, records)
        self.check(kernel, 1, records)
        self.assertEqual(kernel.touch(["R001", "R002"], 2), "some")
        self.assertEqual(kernel.touch(["R001", "R003"], 2), "all")

    def test_withdrawal_can_undo_a_contradiction(self):
        """The counterexample of proposition P3 in PRIOR-ART.md."""
        records = [rec(i + 1, [0], v) for i, v in enumerate((5, 5, 5, 9))]
        kernel = self.filled(1, records)
        self.assertEqual(kernel.report(2)[2]["R004"], "contradictory")
        kernel.retract(records[0])
        self.assertEqual(kernel.report(2)[2]["R004"], "undetermined")

    def test_contradicting_evidence_beyond_the_bound_leaves_no_rule(self):
        records = [rec(i + 1, [0], v) for i, v in enumerate((1, 5, 9, 13))]
        self.assertEqual(self.filled(1, records).report(2)[0], "empty")

    def test_no_records_means_every_rule(self):
        self.assertEqual(self.make(1).report(2)[0], "underdetermined")

    def test_official_development_worlds(self):
        for seed in (1, 2):
            packet, _ = generate(f"dev:{seed}")
            for law in packet["laws"]:
                records = [r for r in packet["records"] if r["law"] == law["id"]]
                with self.subTest(seed=seed, law=law["id"]):
                    self.check(self.filled(law["arity"], records), law["arity"], records)

    def test_random_laws_and_bounds(self):
        for seed in range(12):
            arity = 1 + seed % 2
            records = random_records(seed, arity, 6 + seed, seed % 4, points=3 if seed % 3 == 0 else None)
            kernel = self.filled(arity, records)
            for k in (0, 2, 3):
                with self.subTest(seed=seed, k=k):
                    self.check(kernel, arity, records, k)

    def test_touch_matches_the_oracle(self):
        rng = random.Random(7)
        for seed in range(6):
            records = random_records(100 + seed, 1 + seed % 2, 9, 2)
            kernel = self.filled(1 + seed % 2, records)
            for _ in range(5):
                ids = rng.sample([r["id"] for r in records], rng.randint(1, 4))
                with self.subTest(seed=seed, ids=ids):
                    self.assertEqual(kernel.touch(ids, 2), reference_touch(1 + seed % 2, records, ids))

    def test_any_order_of_adding_and_withdrawing(self):
        for seed in range(4):
            rng = random.Random(seed)
            arity = 1 + seed % 2
            waiting, live, kernel = random_records(200 + seed, arity, 10, 2), [], self.make(arity)
            for step in range(16):
                if waiting and (rng.random() < 0.65 or not live):
                    live.append(waiting.pop())
                    kernel.add(live[-1])
                elif live:
                    kernel.retract(live.pop(rng.randrange(len(live))))
                with self.subTest(seed=seed, step=step):
                    self.check(kernel, arity, live)


class Positions(unittest.TestCase):
    def test_positions_are_the_set_bits_in_order(self):
        rng = random.Random(1)
        for density in (0.0, 0.01, 0.5, 1.0):
            want = [i for i in range(3000) if rng.random() < density]
            self.assertEqual(list(positions(sum(1 << i for i in want))), want)

    def test_members_names_every_rule_once_in_lane_order(self):
        for arity in (1, 2):
            space = space_for(arity)
            rules = list(space.members(space.valid))
            self.assertEqual(len(set(rules)), space.rules)
            for rule in rules[::97]:  # the name belongs to the bit: that rule alone fits itself
                i = rules.index(rule)
                where = list(positions(space.valid))[i]
                self.assertEqual(list(space.members(1 << where)), [rule])
            self.assertEqual({f for f, _ in rules}, set(space.families))


class CountsTest(Kernel, unittest.TestCase):
    make = Counts

    def test_identical_readings_share_one_bitmap_until_the_last_is_withdrawn(self):
        kernel = Counts(1)
        records = [rec(i, [3], 7) for i in (1, 2, 3)] + [rec(4, [5], 7)]
        for r in records:
            kernel.add(r)
        self.assertIs(kernel.missed["R001"], kernel.missed["R002"])
        self.assertEqual(len(kernel.readings), 2)
        kernel.retract(records[0])
        kernel.retract(records[1])
        self.assertEqual(len(kernel.readings), 2)
        kernel.retract(records[2])
        self.assertEqual(len(kernel.readings), 1)
        self.check(kernel, 1, records[3:])


class ConsensusTest(Kernel, unittest.TestCase):
    make = Consensus


class SqlTest(Kernel, unittest.TestCase):
    make = Sql


class Published(unittest.TestCase):
    def test_bound(self):
        self.assertEqual(MAX_FAULTS, 2)


if __name__ == "__main__":
    unittest.main()
