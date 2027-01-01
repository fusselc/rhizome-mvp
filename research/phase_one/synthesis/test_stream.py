"""Independent tests of the scenarios and evaluator, with hand-checked verdicts."""

import unittest
from copy import deepcopy

from genesis.contract.answer import ANSWER_SCHEMA
from genesis.contract.packet import PACKET_SCHEMA, task_for, validate_packet

from .stream import assess, events, reference


def fixture():
    # L01 has spent both faults on R007 and R008, so the +1000 edit is infeasible.
    # L02 fixes the intercept and leaves every slope possible.
    points = [(0, 1), (1, 3)] * 3 + [(0, 99)] * 2 + [(0, 3)] * 3
    return validate_packet({
        "schema": PACKET_SCHEMA,
        "task": task_for(["affine"]),
        "limits": {"inference": 1000, "traversal": 1000},
        "laws": [{"id": "L02", "arity": 1}, {"id": "L01", "arity": 1}],
        "records": [
            {"id": f"R{i:03}", "law": "L01" if i <= 8 else "L02",
             "inputs": [x], "value": y, "tolerance": 0}
            for i, (x, y) in enumerate(points, 1)
        ],
        "claims": [
            {"id": "C001", "op": "reading", "derived_from": ["R001"], "mentions": [], "value": 1},
            {"id": "C002", "op": "reading", "derived_from": ["R002"], "mentions": [], "value": 3},
            {"id": "C003", "op": "sum", "derived_from": ["C002", "C001"], "mentions": ["C004"], "value": 4},
            {"id": "C004", "op": "reading", "derived_from": ["R009"], "mentions": [], "value": 3},
        ],
        "queries": ["C002", "C003"],
    })


def affine(a, b):
    return {"family": "affine", "params": [a, b]}


def initial():
    return {
        "schema": ANSWER_SCHEMA,
        "laws": {
            "L01": {"status": "determined", "rule": affine(2, 1)},
            "L02": {"status": "underdetermined", "witnesses": [affine(0, 3), affine(1, 3)]},
        },
        "records": {f"R{i:03}": "contradictory" if i in (7, 8) else "consistent" for i in range(1, 12)},
        "claims": {
            "C002": {"status": "sound", "sources": {"R002": ["C002", "R002"]}},
            "C003": {"status": "sound", "sources": {"R001": ["C003", "C001", "R001"],
                                                     "R002": ["C003", "C002", "R002"]}},
        },
        "work": {"inference": 11, "traversal": 5},
    }


class Revisions(unittest.TestCase):
    def setUp(self):
        packet = fixture()
        self.snapshots = list(events(packet))
        self.refs = reference(packet, self.snapshots)

    def test_events_follow_sources_only_and_restore_input(self):
        self.assertEqual([k for k, _ in self.snapshots],
                         ["initial", "add", "correct", "withdraw", "reinstate", "withdraw_copy"])
        packet = fixture()
        packet["queries"].append("C004")
        seq = list(events(packet))
        self.assertEqual(len(seq), 11)
        self.assertEqual(seq[1][1][-1]["value"], 1001)
        self.assertEqual(seq[6][1][-1]["value"], 1003)
        self.assertEqual(seq[1][1][-1]["id"], seq[2][1][-1]["id"])
        self.assertNotEqual(seq[1][1][-1]["id"], seq[6][1][-1]["id"])
        self.assertEqual(seq[2][1], seq[4][1])
        self.assertEqual(seq[5][1], seq[10][1])
        self.assertEqual(seq[10][1], packet["records"])
        self.assertEqual(self.refs[0], self.refs[-1])
        self.assertEqual(self.refs[2], self.refs[4])

    def test_detectably_false_bound_and_stale_answer(self):
        old = initial()
        correct = assess(self.refs[0], old, [], None)
        self.assertEqual(correct, dict(q=2, n=2, eligible=2, wrong=0, missing=0,
                                       withdrawn=0, inconsistent=0, suspended=0))
        stale = deepcopy(old)
        stale["records"]["R012"] = "contradictory"
        self.assertEqual(assess(self.refs[1], stale, [], old)["wrong"], 12)
        suppressed = deepcopy(stale)
        suppressed["laws"]["L01"] = {"status": "unresolved"}
        for i in range(1, 9):
            suppressed["records"][f"R{i:03}"] = "unresolved"
        suppressed["records"]["R012"] = "unresolved"
        for q in suppressed["claims"].values():
            q["status"] = "unresolved"
        lost = ["C002", "C003", "L01"] + [f"R{i:03}" for i in range(1, 9)]
        checked = assess(self.refs[1], suppressed, lost, old)
        self.assertEqual(checked, dict(q=0, n=2, eligible=0, wrong=0, missing=0,
                                      withdrawn=11, inconsistent=1, suspended=0))
        self.assertGreater(assess(self.refs[1], suppressed, lost[:-1], old)["wrong"], 0)

    def test_suspension_propagates_even_with_an_identical_copy(self):
        corrected = initial()
        corrected["records"]["R012"] = "consistent"
        live = deepcopy(corrected)
        del live["records"]["R001"]
        live["claims"]["C003"] = {"status": "unresolved", "sources": {}}
        lost = ["C003", "R001"]
        checked = assess(self.refs[3], live, lost, corrected)
        self.assertEqual(checked, dict(q=1, n=2, eligible=1, wrong=0, missing=0,
                                      withdrawn=2, inconsistent=0, suspended=1))
        self.assertEqual(assess(self.refs[4], corrected, [], live)["wrong"], 0)
        self.assertEqual(assess(self.refs[5], initial(), ["R012"], corrected)["wrong"], 0)
        self.assertGreater(assess(self.refs[3], live, lost + ["R002"], corrected)["wrong"], 0)
        live["claims"]["C003"]["sources"] = corrected["claims"]["C003"]["sources"]
        self.assertGreater(assess(self.refs[3], live, lost, corrected)["wrong"], 0)

    def test_semantic_errors_and_abstentions(self):
        ref = self.refs[0]
        answer = initial()
        answer["laws"]["L02"]["witnesses"][0] = affine(2, 3)
        self.assertEqual(assess(ref, answer, [], initial())["wrong"], 0)
        answer["laws"]["L02"]["witnesses"][0] = affine(1, 3)
        answer["laws"]["L01"]["rule"] = affine(3, 1)
        answer["records"]["R001"] = "unresolved"
        answer["claims"]["C002"]["status"] = "unresolved"
        answer["claims"]["C003"]["sources"]["R001"] = ["C003", "C004", "R001"]
        scored = assess(ref, answer, [], None)
        self.assertEqual((scored["wrong"], scored["missing"], scored["q"]), (3, 2, 0))
        del answer["records"]["R008"]
        self.assertGreater(assess(ref, answer, [], None)["wrong"], 0)

    def test_changed_determined_rule_must_be_withdrawn(self):
        previous = initial()
        previous["laws"]["L01"]["rule"] = affine(3, 1)
        self.assertEqual(assess(self.refs[0], initial(), ["L01"], previous)["wrong"], 0)
        self.assertGreater(assess(self.refs[0], initial(), [], previous)["wrong"], 0)


if __name__ == "__main__":
    unittest.main()
