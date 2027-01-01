import unittest

from genesis.contract.codec import dumps
from genesis.generator.world import generate

from .. import evaluate, history
from ..seeds import evaluation_seeds


class Seeds(unittest.TestCase):
    def test_seeds_follow_from_the_commit_alone(self):
        self.assertEqual(evaluation_seeds("a"), evaluation_seeds("a"))
        self.assertNotEqual(evaluation_seeds("a"), evaluation_seeds("b"))
        self.assertEqual(len(set(evaluation_seeds("a"))), 30)


class HeldOut(unittest.TestCase):
    def test_only_proofs_from_record_labels_count(self):
        packet = {"queries": ["C003"], "claims": [
            {"id": "C001", "derived_from": ["R001"]}, {"id": "C002", "derived_from": ["R002"]},
            {"id": "C003", "derived_from": ["C001", "C002"]}, {"id": "C004", "derived_from": ["R003"]}]}
        records = {"R001": "consistent", "R002": "contradictory", "R003": "undetermined"}
        self.assertEqual(evaluate.held_out(packet, None, {"records": records}), [2, 3])


@unittest.skipUnless(history.available(), "the historical commits are not in this clone")
class Staging(unittest.TestCase):
    def test_every_system_runs_in_the_sandbox_and_is_right(self):
        packet, truth = generate("dev:1")
        for name in evaluate.FULL:
            with self.subTest(system=name):
                result = evaluate.sandboxed(name, dumps(packet))
                got = evaluate.resolved(packet, truth, result["stdout"], result["stderr"], result["outcome"])
                self.assertEqual(got["wrong"], 0)
                if name != "floor":
                    self.assertEqual(*got["claims"])

    def test_no_system_is_ever_wrong_under_a_record_budget(self):
        rows = evaluate.budget_case((1, "faults-max"))
        self.assertEqual(len(rows), 3 * len(evaluate.BUDGET))
        for r in rows:
            self.assertEqual(r["wrong"], 0, r["system"])
            if r["system"].startswith(("counts", "astra")):
                self.assertLessEqual(r["inference"], 95 * r["cap"] / 100 + 1)


if __name__ == "__main__":
    unittest.main()
