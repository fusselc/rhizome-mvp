import unittest

from genesis.contract.families import predict
from genesis.contract.packet import validate_packet

from ..cases import derivations, law_case, with_copies


def misses(rule, records):
    return {r["id"] for r in records if abs(predict(*rule, r["inputs"]) - r["value"]) > r["tolerance"]}


class LawCase(unittest.TestCase):
    def test_true_rule_misses_exactly_the_false_records(self):
        for i in range(40):
            case = law_case(f"t|{i}", faults=i % 5)
            self.assertEqual(misses(case["rule"], case["records"]), case["false"])
            self.assertEqual(len(case["false"]), i % 5)
            self.assertTrue(8 <= len(case["records"]) <= 18)

    def test_size_can_be_fixed(self):
        self.assertEqual(len(law_case("s", faults=1, n=40)["records"]), 40)

    def test_same_seed_same_case(self):
        self.assertEqual(law_case("a", 2), law_case("a", 2))
        self.assertNotEqual(law_case("a", 2), law_case("b", 2))


class Copies(unittest.TestCase):
    def test_copies_repeat_one_false_reading_of_one_source(self):
        case = with_copies(law_case("c", faults=0), "c", 3)
        copies = [r for r in case["records"] if r["id"] in case["false"]]
        self.assertEqual(len(copies), 3)
        self.assertEqual(len({(tuple(r["inputs"]), r["value"]) for r in copies}), 1)
        self.assertEqual(len({case["source"][r["id"]] for r in copies}), 1)
        self.assertEqual(len(set(case["source"].values())), len(case["records"]) - 2)
        self.assertEqual(misses(case["rule"], case["records"]), case["false"])


class Derivations(unittest.TestCase):
    def test_a_valid_packet_of_the_wanted_size(self):
        packet = validate_packet(derivations("d", 300))
        self.assertEqual(len(packet["claims"]), 300)
        self.assertEqual(len(packet["queries"]), 30)


if __name__ == "__main__":
    unittest.main()
