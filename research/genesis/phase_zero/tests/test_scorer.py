"""Scorer checks with hand-counted expectations and deliberately bad answers."""

import copy
import unittest

from genesis.contract.codec import dumps
from genesis.evaluator.score import IntegrityError, check_truth, empty_answer, score, score_all

from .support import dev_world, line_world, silent_world, split_world
from .test_investigators import as_truth

LINE = {"family": "affine", "params": [2, 1]}


def line_answer():
    """The right answer to line_world, written out by hand."""
    world = line_world()
    return {
        "schema": "genesis.answer/1",
        "laws": {"L01": {"status": "determined", "rule": LINE}},
        "records": {r["id"]: "consistent" for r in world["records"]} | {"R012": "contradictory"},
        "claims": {
            "C004": {"status": "sound", "sources": {"R001": ["C004", "C001", "R001"], "R011": ["C004", "C002", "R011"]}},
            "C005": {
                "status": "tainted",
                "sources": {
                    "R001": ["C005", "C004", "C001", "R001"],
                    "R011": ["C005", "C004", "C002", "R011"],
                    "R012": ["C005", "C003", "R012"],
                },
            },
        },
        "work_units": 0,
    }


def grade(answer, world=None, truth=None):
    world = world or line_world()
    return score(world, truth or as_truth(world), answer if isinstance(answer, bytes) else dumps(answer))


def value(result, section, key):
    return result[section][key]["value"]


class RuleRecovery(unittest.TestCase):
    def verdict(self, entry, world=None):
        world = world or line_world()
        answer = empty_answer(world)
        answer["laws"]["L01"] = entry
        result = grade(answer, world)
        self.assertTrue(result["valid"], result["problem"])
        return result["rule_recovery"]["verdicts"]["L01"]

    def test_equivalent_rules_score_the_same(self):
        for rule in (LINE, {"family": "quadratic", "params": [0, 2, 1]}):
            self.assertEqual(self.verdict({"status": "determined", "rule": rule}), "correct")

    def test_near_miss_is_wrong(self):
        for rule in ({"family": "affine", "params": [2, 2]}, {"family": "quadratic", "params": [1, 2, 1]}):
            self.assertEqual(self.verdict({"status": "determined", "rule": rule}), "wrong_rule")

    def test_unwarranted_doubt_is_not_rewarded(self):
        entry = {"status": "underdetermined", "witnesses": [LINE, {"family": "affine", "params": [2, 2]}]}
        self.assertEqual(self.verdict(entry), "overcautious")

    def test_open_law_needs_two_real_witnesses(self):
        five = {"family": "affine", "params": [0, 5]}
        step = {"family": "threshold", "params": [1, 5, -9]}
        cases = [
            ([five, step], "correct"),
            ([step, five], "correct"),
            ([{"family": "modular", "params": [6, 1, 5]}, five], "correct"),
            ([five, five], "bad_witnesses"),
            ([five, {"family": "quadratic", "params": [0, 0, 5]}], "bad_witnesses"),  # same rule, other name
            ([five, {"family": "affine", "params": [0, 6]}], "bad_witnesses"),  # not admissible
        ]
        for witnesses, expected in cases:
            with self.subTest(witnesses=witnesses):
                entry = {"status": "underdetermined", "witnesses": witnesses}
                self.assertEqual(self.verdict(entry, silent_world()), expected)

    def test_confident_guess_on_open_law_is_an_overclaim(self):
        """Even the generator's true hidden rule earns nothing if the evidence cannot show it."""
        packet, truth = dev_world(1)
        answer = empty_answer(packet)
        for law_id, hidden in truth["hidden_laws"].items():
            answer["laws"][law_id] = {"status": "determined", "rule": hidden["rule"]}
        result = score(packet, truth, dumps(answer))["rule_recovery"]
        self.assertEqual(result["determined_recovered"], {"num": 4, "den": 4, "value": 1.0})
        self.assertEqual(result["underdetermined_shown"], {"num": 0, "den": 4, "value": 0.0})
        self.assertEqual(sorted(result["verdicts"].values()), ["correct"] * 4 + ["overclaimed"] * 4)


class ConflictDetection(unittest.TestCase):
    def test_hand_counted_confusion(self):
        answer = line_answer()
        answer["records"]["R001"] = "contradictory"
        answer["records"]["R002"] = "unresolved"
        got = grade(answer)["conflict_detection"]
        self.assertEqual(got["precision"], {"num": 1, "den": 2, "value": 0.5})
        self.assertEqual(got["recall"], {"num": 1, "den": 1, "value": 1.0})
        self.assertEqual(got["f1"], {"num": 2, "den": 3, "value": 0.666667})
        self.assertEqual(got["label_accuracy"], {"num": 10, "den": 12, "value": 0.833333})
        self.assertEqual(got["unresolved"], 1)

    def test_flagging_everything_is_punished(self):
        answer = line_answer()
        answer["records"] = dict.fromkeys(answer["records"], "contradictory")
        world = line_world()
        truth = as_truth(world)
        truth["hidden_records"]["R011"] = {"injected": False, "offset": 1}
        got = grade(answer, world, truth)["conflict_detection"]
        self.assertEqual(got["precision"]["value"], round(1 / 12, 6))
        self.assertEqual(got["noise_called_contradiction"], {"num": 1, "den": 1, "value": 1.0})

    def test_nothing_to_measure_is_null_not_perfect(self):
        world = silent_world()
        got = grade(empty_answer(world), world)
        for key in ("precision", "recall", "f1", "undetermined_recognised"):
            self.assertIsNone(got["conflict_detection"][key]["value"], key)
        self.assertIsNone(got["traceability"]["exact"]["value"])

    def test_undetermined_is_neither_hit_nor_false_alarm(self):
        world = split_world()
        answer = empty_answer(world)
        answer["records"] = dict.fromkeys(answer["records"], "undetermined")
        got = grade(answer, world)["conflict_detection"]
        self.assertIsNone(got["f1"]["value"])
        self.assertEqual(got["undetermined_recognised"]["value"], 1.0)


class Traceability(unittest.TestCase):
    def test_right_answer_is_perfect(self):
        got = grade(line_answer())
        for section, keys in {
            "traceability": ("exact", "source_precision", "source_recall", "valid_chains", "claim_status_accuracy"),
            "conflict_detection": ("precision", "recall", "f1", "label_accuracy"),
            "rule_recovery": ("accuracy",),
        }.items():
            for key in keys:
                self.assertEqual(value(got, section, key), 1.0, key)

    def test_missing_extra_and_broken_chains(self):
        cases = {
            "missing source": (lambda s: s.pop("R001"), "source_recall", (4, 5)),
            "extra source": (lambda s: s.update(R002=["C004", "C001", "R002"]), "source_precision", (5, 6)),
            "chain skips a hop": (lambda s: s.update(R001=["C004", "R001"]), "valid_chains", (4, 5)),
            "chain through a mention": (lambda s: s.update(R001=["C004", "C003", "R001"]), "valid_chains", (4, 5)),
            "chain starts elsewhere": (lambda s: s.update(R001=["C001", "R001"]), "valid_chains", (4, 5)),
            "empty chain": (lambda s: s.update(R001=[]), "valid_chains", (4, 5)),
        }
        for name, (damage, metric, (num, den)) in cases.items():
            with self.subTest(name):
                answer = line_answer()
                damage(answer["claims"]["C004"]["sources"])
                got = grade(answer)["traceability"]
                self.assertEqual((got[metric]["num"], got[metric]["den"]), (num, den))
                self.assertEqual(got["exact"], {"num": 1, "den": 2, "value": 0.5})


class BadOutput(unittest.TestCase):
    def test_malformed_output_scores_as_silence(self):
        world = line_world()
        silence = grade(empty_answer(world))
        for raw in (b"", b"not json", b"[]", b'{"schema":"genesis.answer/1"}', dumps(line_answer())[:-20], b"\x00" * 50):
            with self.subTest(raw=raw[:12]):
                got = grade(raw)
                self.assertFalse(got["valid"])
                for section in ("conflict_detection", "traceability", "rule_recovery"):
                    self.assertEqual(got[section], silence[section])

    def test_silence_earns_nothing(self):
        got = grade(empty_answer(line_world()))
        self.assertEqual(value(got, "rule_recovery", "accuracy"), 0.0)
        self.assertEqual(value(got, "conflict_detection", "f1"), 0.0)
        self.assertEqual(value(got, "traceability", "exact"), 0.0)

    def test_canary_in_output_or_stderr_voids_the_answer(self):
        packet, truth = dev_world(1)
        good = dumps(empty_answer(packet))
        for stdout, stderr in ((truth["canary"].encode(), b""), (good, truth["canary"].encode()), (good, truth["seed"].encode())):
            got = score(packet, truth, stdout, stderr)
            self.assertFalse(got["valid"])
            self.assertIn("LEAK", got["problem"])
        self.assertTrue(score(packet, truth, good)["valid"])


class Integrity(unittest.TestCase):
    def test_good_pair_passes_and_tampering_fails(self):
        packet, truth = dev_world(1)
        raw = dumps(packet)
        check_truth(raw, truth)
        first = next(iter(truth["hidden_records"]))
        edits = {
            "other packet": lambda t: t.update(packet_sha256="0" * 64),
            "edited label": lambda t: t["reference"]["records"].update({first: "undetermined"}),
            "edited fault flag": lambda t: t["hidden_records"][first].update(
                injected=not t["hidden_records"][first]["injected"]
            ),
            "edited hidden rule": lambda t: t["hidden_laws"]["L01"].update(
                rule={"family": "affine2", "params": [0, 0, 0]}
            ),
        }
        for name, edit in edits.items():
            bad = copy.deepcopy(truth)
            edit(bad)
            with self.subTest(name), self.assertRaises(IntegrityError):
                check_truth(raw, bad)

    def test_scores_do_not_depend_on_system_order_or_name(self):
        packet, truth = dev_world(1)
        silent = (dumps(empty_answer(packet)), b"")
        broken = (b"broken", b"")
        one = score_all(dumps(packet), truth, {"rhizome": silent, "table": broken})
        two = score_all(dumps(packet), truth, {"table": broken, "rhizome": silent})
        swapped = score_all(dumps(packet), truth, {"table": silent, "rhizome": broken})
        self.assertEqual(dumps(one), dumps(two))
        self.assertEqual(one["systems"]["rhizome"], swapped["systems"]["table"])


if __name__ == "__main__":
    unittest.main()
