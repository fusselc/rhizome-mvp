import copy
import random
import unittest

from genesis.contract.answer import validate_answer
from genesis.contract.codec import dumps
from genesis.contract.families import enumerate_family, families_for, predict
from genesis.evaluator.score import score
from genesis.investigators import graph_core
from genesis.investigators.__main__ import SYSTEMS as SOLVERS
from genesis.investigators.common import prefixes, solve_last
from genesis.investigators.symbolic import value_range
from genesis.oracle.version_space import analyse

from .support import SYSTEMS, dev_world, line_world, record, silent_world, split_world


def as_truth(packet, reference=None):
    """Minimal truth artifact for scoring hand-made packets."""
    return {
        "canary": "canary-not-present",
        "seed": "seed-not-present",
        "reference": reference or analyse(packet),
        "hidden_records": {r["id"]: {"injected": False, "offset": 0} for r in packet["records"]},
    }


def shuffled(packet, seed):
    rng = random.Random(seed)
    out = copy.deepcopy(packet)
    for section in ("laws", "records", "claims", "queries"):
        rng.shuffle(out[section])
    for c in out["claims"]:
        rng.shuffle(c["mentions"])
    return out


class Correctness(unittest.TestCase):
    def assertPerfect(self, packet, name, truth=None):
        result = score(packet, truth or as_truth(packet), dumps(SOLVERS[name](packet)))
        self.assertTrue(result["valid"], result["problem"])
        self.assertEqual(result["conflict_detection"]["label_accuracy"]["value"], 1.0, name)
        self.assertEqual(result["rule_recovery"]["accuracy"]["value"], 1.0, name)
        if packet["queries"]:
            for key in ("exact", "valid_chains", "claim_status_accuracy"):
                self.assertEqual(result["traceability"][key]["value"], 1.0, (name, key))

    def test_all_systems_on_hand_worlds(self):
        for make in (line_world, split_world, silent_world):
            for name in SYSTEMS:
                with self.subTest(world=make.__name__, system=name):
                    self.assertPerfect(make(), name)

    def test_all_systems_agree_with_the_oracle_on_dev_seeds(self):
        """Four different algorithms and an exhaustive scan must all say the same thing."""
        for n in range(1, 9):
            packet, truth = dev_world(n)
            for name in SYSTEMS:
                with self.subTest(seed=n, system=name):
                    self.assertPerfect(packet, name, truth)

    def test_input_order_is_irrelevant(self):
        packet = dev_world(1)[0]
        for name in SYSTEMS:
            expected = dumps(SOLVERS[name](packet))
            for seed in range(3):
                with self.subTest(system=name, shuffle=seed):
                    self.assertEqual(dumps(SOLVERS[name](shuffled(packet, seed))), expected)

    def test_solver_does_not_modify_its_input(self):
        packet = dev_world(1)[0]
        before = dumps(packet)
        for name in SYSTEMS:
            SOLVERS[name](packet)
        self.assertEqual(dumps(packet), before)


class Budget(unittest.TestCase):
    def test_partial_answers_are_never_wrong(self):
        """Out of work means 'unresolved', never a guess, for every system."""
        base, truth = dev_world(2)
        ref = truth["reference"]
        for limit in (0, 1, 500, 3000, 9000, 20000):
            packet = {**base, "limits": {"work_units": limit}}
            for name in SYSTEMS:
                with self.subTest(limit=limit, system=name):
                    answer = validate_answer(packet, SOLVERS[name](packet))
                    self.assertLessEqual(answer["work_units"], limit)
                    for rid, tag in answer["records"].items():
                        self.assertIn(tag, ("unresolved", ref["records"][rid]))
                    for cid, c in answer["claims"].items():
                        self.assertIn(c["status"], ("unresolved", ref["claims"][cid]["status"]))
                    verdicts = score(packet, truth, dumps(answer))["rule_recovery"]["verdicts"]
                    self.assertLessEqual(set(verdicts.values()), {"correct", "unresolved"})
        self.assertIn("unresolved", verdicts.values(), "the largest limit should still bind for the last system")

    def test_default_limit_covers_every_system(self):
        for n in range(1, 9):
            packet = dev_world(n)[0]
            for name in SYSTEMS:
                self.assertLess(SOLVERS[name](packet)["work_units"], packet["limits"]["work_units"] // 5)


class Fairness(unittest.TestCase):
    def test_rhizome_without_weights_is_the_ordinary_graph(self):
        packet = dev_world(1)[0]
        flat = graph_core.solve_graph(packet, {r["id"]: 0 for r in packet["records"]}, lambda node: 1)
        self.assertEqual(dumps(flat), dumps(SOLVERS["graph"](packet)))

    def test_graph_and_rhizome_reach_the_same_verdicts(self):
        for n in range(1, 9):
            packet = dev_world(n)[0]
            a, b = SOLVERS["graph"](packet), SOLVERS["rhizome"](packet)
            for section in ("laws", "records"):
                self.assertEqual(a[section], b[section])

    def test_scrambled_evidence_destroys_the_score(self):
        """Negative control: with values shuffled between records the answer key is unreachable."""
        packet, truth = dev_world(1)
        scrambled = copy.deepcopy(packet)
        values = [r["value"] for r in scrambled["records"]]
        random.Random(0).shuffle(values)
        for r, value in zip(scrambled["records"], values):
            r["value"] = value
        for name in SYSTEMS:
            result = score(packet, truth, dumps(SOLVERS[name](scrambled)))
            self.assertLessEqual(result["rule_recovery"]["accuracy"]["value"], 0.25, name)
            self.assertLessEqual(result["conflict_detection"]["f1"]["num"], 0, name)


class SearchPrimitives(unittest.TestCase):
    """The shared shortcuts must be exact, or every system would inherit the same bug."""

    SAMPLES = {1: [[0], [1], [4], [9]], 2: [[0, 0], [0, 5], [3, 1], [5, 4]]}

    def test_solve_last_equals_enumeration(self):
        for arity, inputs in self.SAMPLES.items():
            for family in families_for(arity):
                by_prefix = {}
                for params in enumerate_family(family):
                    by_prefix.setdefault(params[:-1], []).append(params)
                self.assertEqual(sorted(by_prefix), prefixes(family))
                for point in inputs:
                    for value, tolerance in ((0, 0), (5, 1), (-7, 1), (30, 0)):
                        r = record(1, "L01", point, value, tolerance)
                        for prefix, members in by_prefix.items():
                            expected = {p[-1] for p in members if abs(predict(family, p, point) - value) <= tolerance}
                            self.assertEqual(set(solve_last(family, prefix, r)), expected, (family, prefix, point))

    def test_box_bounds_contain_every_member(self):
        rng = random.Random(1)
        for arity, inputs in self.SAMPLES.items():
            for family in families_for(arity):
                members = list(enumerate_family(family))
                for _ in range(300):
                    a, b = rng.choice(members), rng.choice(members)
                    box = tuple((min(p), max(p)) for p in zip(a, b))
                    for point in inputs:
                        lo, hi = value_range(family, box, point)
                        for params in (a, b):
                            self.assertTrue(lo <= predict(family, params, point) <= hi, (family, box, point))


if __name__ == "__main__":
    unittest.main()
