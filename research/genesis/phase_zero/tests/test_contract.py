import copy
import unittest

from genesis.contract.answer import validate_answer
from genesis.contract.codec import ContractError, dumps, loads
from genesis.contract.families import FAMILIES, hypothesis_count, is_valid, predict, signature
from genesis.contract.packet import full_limits, task_for, validate_packet
from genesis.evaluator.score import empty_answer

from .support import dev_world, line_world, packet, record


class Families(unittest.TestCase):
    def test_formulas_against_hand_computed_values(self):
        cases = [
            ("affine", (2, 1), [3], 7),
            ("affine", (-6, 15), [9], -39),
            ("quadratic", (-1, 2, 3), [4], -5),
            ("modular", (7, 3, 2), [4], 0),
            ("modular", (5, 4, 3), [9], 4),
            ("threshold", (3, -2, 8), [2], -2),
            ("threshold", (3, -2, 8), [3], 8),
            ("affine2", (2, -3, 4), [5, 1], 11),
            ("gated", (2, 3, -1), [4, 2], 12),
            ("gated", (2, 3, -1), [4, 1], -4),
        ]
        for family, params, inputs, expected in cases:
            with self.subTest(family=family, inputs=inputs):
                self.assertEqual(predict(family, params, inputs), expected)

    def test_family_sizes_by_hand(self):
        modular = sum(m * (m - 1) for m in range(5, 12))
        self.assertEqual(hypothesis_count(1), 13 * 31 + 7 * 13 * 25 + modular + 9 * 21 * 21)
        self.assertEqual(hypothesis_count(2), 13 * 13 * 25 + 5 * 13 * 13)

    def test_equivalence_crosses_families(self):
        self.assertEqual(signature("affine", (2, 1)), signature("quadratic", (0, 2, 1)))
        self.assertEqual(signature("threshold", (2, 4, 4)), signature("threshold", (7, 4, 4)))
        self.assertNotEqual(signature("affine", (2, 1)), signature("affine", (2, 2)))

    def test_membership(self):
        self.assertTrue(is_valid("modular", (5, 4, 4)))
        for family, params in [("modular", (5, 5, 0)), ("affine", (7, 0)), ("affine", (1,)),
                               ("affine", (True, 0)), ("nope", (1, 1))]:  # fmt: skip
            self.assertFalse(is_valid(family, params), (family, params))
        self.assertEqual(set(FAMILIES), {"affine", "quadratic", "modular", "threshold", "affine2", "gated"})


class Codec(unittest.TestCase):
    def test_rejects_ambiguous_json(self):
        for text in (b'{"a":1,"a":2}', b'{"a":1.0}', b'{"a":NaN}', b'{"a":1e3}', b"{", b"\xff", b"[" * 100000):
            with self.subTest(text=text[:20]), self.assertRaises(ContractError):
                loads(text)

    def test_round_trip_is_canonical(self):
        packet = dev_world(1)[0]
        self.assertEqual(dumps(loads(dumps(packet))), dumps(packet))


class PacketSchema(unittest.TestCase):
    def test_generated_and_hand_packets_validate(self):
        for packet in (dev_world(1)[0], line_world()):
            validate_packet(packet)

    def test_rejects_damage(self):
        def edit(path, value):
            def apply(p):
                *parents, last = path
                for key in parents:
                    p = p[key]
                p[last] = value

            return apply

        damage = {
            "extra top-level key": edit(["seed"], 1),
            "extra record key": edit(["records", 0, "hint"], 1),
            "extra law key": edit(["laws", 0, "category"], "clear"),
            "changed task": edit(["task"], {}),
            "unknown schema": edit(["schema"], "genesis.packet/1"),
            "float limit": edit(["limits", "inference"], 1.5),
            "negative limit": edit(["limits", "traversal"], -1),
            "old single limit": edit(["limits"], {"work_units": 5}),
            "unknown family": edit(["task", "families", "cubic"], {}),
            "reworded family": edit(["task", "families", "affine", "formula"], "y = x"),
            "no family for this law": edit(["task"], task_for(["affine2", "gated"])),
            "bool value": edit(["records", 0, "value"], True),
            "input outside domain": edit(["records", 0, "inputs"], [10]),
            "wrong arity": edit(["records", 0, "inputs"], [1, 1]),
            "unhashable law": edit(["records", 0, "law"], []),
            "negative tolerance": edit(["records", 0, "tolerance"], -1),
            "duplicate record id": edit(["records", 0, "id"], "R002"),
            "unknown law": edit(["records", 0, "law"], "L99"),
            "too few records": edit(["records"], []),
            "unknown op": edit(["claims", 0, "op"], "mean"),
            "dangling parent": edit(["claims", 0, "derived_from"], ["R999"]),
            "claim value does not follow": edit(["claims", 3, "value"], 99),
            "cycle": edit(["claims", 3, "derived_from"], ["C005", "C001"]),
            "repeated query": edit(["queries"], ["C004", "C004"]),
            "query is not a claim": edit(["queries"], ["R001"]),
            "laws not a list": edit(["laws"], {}),
        }
        for name, apply in damage.items():
            packet = copy.deepcopy(line_world())
            apply(packet)
            with self.subTest(name), self.assertRaises(ContractError):
                validate_packet(packet)


class Allowance(unittest.TestCase):
    def test_full_limits_by_hand(self):
        """12 records against every one-input rule; 7 links times 2 queries and once more; 12 * 11 / 2 pairs."""
        self.assertEqual(line_world()["limits"], {"inference": 12 * hypothesis_count(1), "traversal": 7 * (2 + 1) + 66})

    def test_fewer_families_mean_a_smaller_allowance_and_fewer_valid_rules(self):
        world = packet({"L01": 1}, [record(i, "L01", [0], 5) for i in (1, 2, 3)], families=["affine", "modular"])
        self.assertEqual(full_limits(world)["inference"], 3 * (13 * 31 + sum(m * (m - 1) for m in range(5, 12))))
        answer = empty_answer(world)
        for family, params, ok in (("affine", [0, 5], True), ("quadratic", [0, 0, 5], False)):
            answer["laws"]["L01"] = {"status": "determined", "rule": {"family": family, "params": params}}
            with self.subTest(family):
                if ok:
                    validate_answer(world, answer)
                else:
                    self.assertRaises(ContractError, validate_answer, world, answer)


class AnswerSchema(unittest.TestCase):
    def test_rejects_malformed_answers(self):
        packet = line_world()
        good = empty_answer(packet)
        validate_answer(packet, good)
        rule = {"family": "affine", "params": [2, 1]}
        damage = {
            "not an object": [],
            "missing section": {k: v for k, v in good.items() if k != "claims"},
            "extra key": {**good, "confidence": 1},
            "missing law": {**good, "laws": {}},
            "unknown status": {**good, "laws": {"L01": {"status": "maybe"}}},
            "status is a list": {**good, "laws": {"L01": {"status": []}}},
            "rule missing": {**good, "laws": {"L01": {"status": "determined"}}},
            "rule out of bounds": {
                **good,
                "laws": {"L01": {"status": "determined", "rule": {"family": "affine", "params": [99, 1]}}},
            },
            "rule of wrong arity": {
                **good,
                "laws": {"L01": {"status": "determined", "rule": {"family": "affine2", "params": [1, 1, 1]}}},
            },
            "one witness": {**good, "laws": {"L01": {"status": "underdetermined", "witnesses": [rule]}}},
            "unknown record": {**good, "records": {**good["records"], "R999": "consistent"}},
            "bad label": {**good, "records": {**good["records"], "R001": "false"}},
            "unhashable label": {**good, "records": {**good["records"], "R001": {}}},
            "unasked claim": {**good, "claims": {**good["claims"], "C001": {"status": "sound", "sources": {}}}},
            "chain not a list": {
                **good,
                "claims": {**good["claims"], "C004": {"status": "sound", "sources": {"R001": "C004"}}},
            },
            "negative work": {**good, "work": {"inference": -1, "traversal": 0}},
            "work of one kind only": {**good, "work": {"inference": 0}},
            "old work field": {k: v for k, v in good.items() if k != "work"} | {"work_units": 0},
        }
        for name, answer in damage.items():
            with self.subTest(name), self.assertRaises(ContractError):
                validate_answer(packet, answer)


if __name__ == "__main__":
    unittest.main()
