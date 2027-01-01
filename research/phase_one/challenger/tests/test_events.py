import unittest

from ..events import events
from .support import random_records


class Events(unittest.TestCase):
    records = random_records(1, 1, 40, 2)

    def replay(self, rate):
        live, arrived = set(), []
        for kind, r in events(self.records, rate, "seed"):
            if kind == "add":
                self.assertNotIn(r["id"], live)
                live.add(r["id"])
                arrived.append(r["id"])
            else:
                live.remove(r["id"])
        return live, arrived

    def test_every_record_arrives_once(self):
        _, arrived = self.replay(0.3)
        self.assertEqual(sorted(arrived), sorted(r["id"] for r in self.records))

    def test_rate_zero_withdraws_nothing(self):
        live, _ = self.replay(0)
        self.assertEqual(len(live), 40)

    def test_withdrawals_follow_the_rate(self):
        kinds = [k for k, _ in events(self.records * 1, 0.5, "x")]
        self.assertTrue(10 <= kinds.count("retract") <= 30, kinds.count("retract"))

    def test_same_seed_same_stream(self):
        first, second = ([(k, r["id"]) for k, r in events(self.records, 0.3, "a")] for _ in range(2))
        self.assertEqual(first, second)
