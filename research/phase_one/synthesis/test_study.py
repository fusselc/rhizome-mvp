"""Tests of evaluator-side accounting using one public development fixture."""

import unittest
from copy import deepcopy
from unittest.mock import patch

from genesis.contract.codec import dumps, sha256
from genesis.evaluator.score import IntegrityError, empty_answer
from genesis.investigators import table_conflict
from synthesis import study


class StudyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.packet, cls.truth = study.world(1)
        cls.answer = table_conflict.solve(cls.packet)

    def test_only_public_seed_numbers(self):
        for invalid in ("1", "dev:1", None, -1, True, 10**9):
            with self.assertRaises(ValueError):
                study.world(invalid)

    def test_stress_copies_change_only_inference(self):
        saved = dumps(self.packet)
        with patch.object(study, "world", return_value=(self.packet, self.truth)):
            cases = list(study.cases(1))
        self.assertEqual(len(cases), 16)
        for profile, cap, packet, truth in cases:
            self.assertIs(truth, self.truth)
            if not cap:
                self.assertIn(profile, study.STOCK)
                self.assertEqual(dumps(packet), saved)
            else:
                self.assertIn(profile, study.STRESS)
                self.assertIn(cap, (25, 50, 75))
                self.assertEqual(packet["limits"]["inference"], len(packet["records"]) * cap // 100)
                self.assertEqual(packet["limits"]["traversal"], self.packet["limits"]["traversal"])
                self.assertEqual(dict(packet, limits=self.packet["limits"]), self.packet)
        self.assertEqual(dumps(self.packet), saved)

    def test_coupled_score_requires_valid_provenance_and_status_on_same_query(self):
        original = study.evaluate(self.packet, self.truth, dumps(self.answer))
        self.assertEqual(original["q"], original["n"])
        self.assertEqual(original["wrong"], 0)
        answer = deepcopy(self.answer)
        first, second, third = self.packet["queries"][:3]
        # Correct labels with a broken path and an omitted source both lose credit.
        rid = next(iter(answer["claims"][first]["sources"]))
        answer["claims"][first]["sources"][rid] = [first, rid]
        answer["claims"][second]["sources"].popitem()
        answer["claims"][third]["status"] = "unresolved"
        answer["records"][self.packet["records"][0]["id"]] = "unresolved"
        row = study.evaluate(self.packet, self.truth, dumps(answer))
        self.assertEqual(row["q"], row["n"] - 3)
        self.assertEqual(row["exact"], row["n"] - 2)
        self.assertEqual(row["unresolved"], 1)
        self.assertEqual(row["unresolved_records"], 1)
        self.assertEqual(row["wrong"], 2)

    def test_abstention_is_distinct_from_invalid_or_leaking_output(self):
        silent = empty_answer(self.packet)
        raw = dumps(silent)
        row = study.evaluate(self.packet, self.truth, raw)
        self.assertEqual(row["execution"], "abstained")
        self.assertEqual(row["unresolved"], row["n"])
        self.assertEqual(row["answer_hash"], sha256(raw))
        silent["work"]["traversal"] = self.packet["limits"]["traversal"] + 1
        bad = study.evaluate(self.packet, self.truth, dumps(silent))
        self.assertEqual(bad["reason"], "over_budget")
        self.assertEqual(bad["invalid"], 1)
        self.assertEqual(bad["unresolved"], 0)
        self.assertNotEqual(row["answer_hash"], bad["answer_hash"])
        leak = study.evaluate(self.packet, self.truth, raw, self.truth["canary"].encode())
        self.assertEqual(leak["reason"], "leak")

    def test_replay_includes_reported_work_but_ignores_timing(self):
        answer = empty_answer(self.packet)
        stats = dict.fromkeys(study.MEASURED, 0)
        first = dumps(answer), dumps(dict(stats, predictions=0)), "ok", 1
        second = dumps(answer), dumps(dict(stats, predictions=0, cpu_ns=9)), "ok", 2
        with patch.object(study, "_invoke", side_effect=[first, second]) as invoke:
            row, timing = study._run(self.packet, self.truth, "000", True)
            self.assertTrue(row["replayed"])
            self.assertEqual(invoke.call_count, 2)
            invoke.assert_called_with(dumps(self.packet), "000")
            self.assertEqual(timing["wall_ns"], 1)
        answer["work"]["inference"] = 1
        with patch.object(study, "_invoke", side_effect=[first, (dumps(answer), *second[1:])]):
            with self.assertRaises(IntegrityError):
                study._run(self.packet, self.truth, "000", True)
