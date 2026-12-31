import copy
import random
import unittest
from pathlib import Path
from unittest import mock

from genesis.contract.answer import validate_answer
from genesis.contract.codec import dumps
from genesis.contract.families import enumerate_family, families_for, predict
from genesis.evaluator.score import score
from genesis.investigators import common, graph_core, rhizome, symbolic, table, table_conflict
from genesis.investigators.__main__ import SYSTEMS as SOLVERS
from genesis.investigators.common import prefixes, solve_last
from genesis.investigators.rhizome import typed_weights
from genesis.investigators.rhizome_shuffled import shuffled_weights
from genesis.investigators.symbolic import value_range
from genesis.oracle.version_space import analyse

from .support import SYSTEMS, claim, dev_world, line_world, packet as make_packet, record, silent_world, split_world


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
        """Different algorithms and an exhaustive scan must all say the same thing."""
        for n in range(1, 7):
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
        cut_short = {"laws": 0, "claims": 0}
        for inference, traversal in ((0, 0), (1, 1), (500, 40), (3000, 10**6), (9000, 150), (10**6, 90), (10**6, 0)):
            packet = {**base, "limits": {"inference": inference, "traversal": traversal}}
            for name in SYSTEMS:
                with self.subTest(limits=packet["limits"], system=name):
                    answer = validate_answer(packet, SOLVERS[name](packet))
                    for kind, used in answer["work"].items():
                        self.assertLessEqual(used, packet["limits"][kind])
                    for rid, tag in answer["records"].items():
                        self.assertIn(tag, ("unresolved", ref["records"][rid]))
                    for cid, c in answer["claims"].items():
                        self.assertIn(c["status"], ("unresolved", ref["claims"][cid]["status"]))
                        self.assertIn(sorted(c["sources"]), ([], ref["claims"][cid]["sources"]))
                        cut_short["claims"] += not c["sources"]
                    verdicts = score(packet, truth, dumps(answer))["rule_recovery"]["verdicts"]
                    self.assertLessEqual(set(verdicts.values()), {"correct", "unresolved"})
                    cut_short["laws"] += "unresolved" in verdicts.values()
        self.assertTrue(all(cut_short.values()), "the limits must really bind")

    def test_full_allowance_covers_every_system(self):
        for n in range(1, 7):
            packet = dev_world(n)[0]
            for name in SYSTEMS:
                for kind, used in SOLVERS[name](packet)["work"].items():
                    self.assertLess(used, packet["limits"][kind] // 2, (n, name, kind))

    def test_each_allowance_limits_its_own_kind_of_work(self):
        base, _ = dev_world(1)
        full = base["limits"]
        for name in SYSTEMS:
            with self.subTest(name):
                no_tracing = SOLVERS[name]({**base, "limits": {**full, "traversal": 0}})
                self.assertFalse(any(c["sources"] for c in no_tracing["claims"].values()))
                self.assertNotIn("unresolved", [law["status"] for law in no_tracing["laws"].values()])
                no_search = SOLVERS[name]({**base, "limits": {**full, "inference": 0}})
                self.assertTrue(all(c["sources"] for c in no_search["claims"].values()))
                self.assertEqual({law["status"] for law in no_search["laws"].values()}, {"unresolved"})


class CountersAreHonest(unittest.TestCase):
    """Counts the operations themselves and compares them with what each system reports.

    This covers the programs in this repository. It cannot show that some other
    program reports honestly, which is why the counters are labelled self-reported.
    """

    def test_every_link_read_is_charged(self):
        base = dev_world(1)[0]
        reads = [0]

        class Links(list):
            def __iter__(self):
                for item in super().__iter__():
                    reads[0] += 1
                    yield item

        packet = {**base, "claims": [{**c, "derived_from": Links(c["derived_from"])} for c in base["claims"]]}
        pairs = len(graph_core.replicate_edges(base))
        self.assertGreater(pairs, 0)
        # Work that is not a link read: pairs weighed, or known sources carried by symbolic.
        weighed = dict.fromkeys(("table_conflict", "graph_degree", "rhizome", "rhizome_shuffled"), pairs)
        other = {"table": 0, "graph": 0, **weighed}
        for name in SYSTEMS:
            reads[0] = 0
            reported = SOLVERS[name](packet)["work"]["traversal"]
            with self.subTest(name):
                self.assertGreater(reads[0], 0)
                if name in other:
                    self.assertEqual(reported, reads[0] + other[name])
                else:
                    self.assertGreater(reported, reads[0])

    def test_every_check_of_a_record_is_charged(self):
        packet = dev_world(1)[0]
        checks = {
            "table": [(table, "solve_last")],
            "table_conflict": [(table, "solve_last")],  # the table's own search, imported unchanged
            "symbolic": [(symbolic, "value_range")],
            **dict.fromkeys(("graph", "graph_degree", "rhizome", "rhizome_shuffled"),
                            [(graph_core, "solve_last"), (graph_core, "agrees")]),
        }  # fmt: skip
        for name in SYSTEMS:
            calls = [0]

            def counted(function):
                def wrapper(*args):
                    calls[0] += 1
                    return function(*args)

                return wrapper

            patches = [mock.patch.object(m, f, counted(getattr(m, f))) for m, f in checks[name]]
            for patch in patches:
                patch.start()
            try:
                reported = SOLVERS[name](packet)["work"]["inference"]
            finally:
                for patch in patches:
                    patch.stop()
            with self.subTest(name):
                self.assertGreater(calls[0], 0)
                self.assertEqual(reported, calls[0])

    def test_meter_refuses_to_pass_its_limit(self):
        meter = common.Meter(3)
        meter.charge(2)
        with self.assertRaises(common.OutOfWork):
            meter.charge(2)
        self.assertEqual((meter.used, meter.left), (2, 1))


def without_work(answer):
    return {k: v for k, v in answer.items() if k != "work"}


class MechanismIsolation(unittest.TestCase):
    """The four graph systems must differ in their edge weights and in nothing else."""

    def test_zero_weights_give_the_ordinary_graph(self):
        packet = dev_world(1)[0]
        zero = graph_core.solve_graph(packet, lambda edges: [0] * len(edges))
        plain = SOLVERS["graph"](packet)
        self.assertEqual(without_work(zero), without_work(plain))
        self.assertEqual(zero["work"]["inference"], plain["work"]["inference"])

    def test_one_type_of_edge_gives_the_degree_graph(self):
        packet = dev_world(1)[0]
        uniform = graph_core.solve_graph(packet, lambda edges: [10] * len(edges))
        self.assertEqual(uniform, SOLVERS["graph_degree"](packet))

    def test_uniform_tension_is_proportional_to_degree(self):
        packet = dev_world(1)[0]
        edges = graph_core.replicate_edges(packet)
        degree = {r["id"]: sum(r["id"] in (a["id"], b["id"]) for a, b in edges) for r in packet["records"]}
        tension = graph_core.record_tension(packet, lambda e: [10] * len(e), common.Meter(10**6))
        self.assertEqual(tension, {rid: 10 * d for rid, d in degree.items()})

    def test_shuffle_keeps_edges_and_weights_but_moves_them(self):
        moved = 0
        for n in range(1, 5):
            packet = dev_world(n)[0]
            edges = graph_core.replicate_edges(packet)
            typed, dealt = typed_weights(edges), shuffled_weights(edges)
            self.assertEqual(sorted(typed), sorted(dealt))
            self.assertEqual(dealt, shuffled_weights(edges), "must be reproducible")
            self.assertEqual(graph_core.replicate_edges(shuffled(packet, n)), edges, "must not depend on input order")
            moved += typed != dealt
        self.assertGreater(moved, 0)

    def test_prototype_constants_are_unchanged(self):
        """CONTESTS 0.90, REFINES 0.10 and EXTENDS 0.20, in hundredths, as audited at 01173ca."""
        from genesis.investigators import rhizome

        self.assertEqual((rhizome.CONTESTS, rhizome.REFINES, graph_core.STEP), (90, 10, 20))

    def test_all_graph_systems_reach_the_same_verdicts(self):
        for n in range(1, 7):
            packet = dev_world(n)[0]
            answers = [SOLVERS[name](packet) for name in ("graph", "graph_degree", "rhizome", "rhizome_shuffled")]
            for answer in answers[1:]:
                for section in ("laws", "records"):
                    self.assertEqual(answer[section], answers[0][section])

    def test_path_weights_come_from_the_evidence_beneath_a_claim(self):
        """Worked by hand: R004 and R005 report 30 and 7 at the same input, so both carry 90."""
        rows = [record(i, "L01", [x], v) for i, (x, v) in enumerate([(0, 1), (1, 3), (2, 5), (3, 30), (3, 7)], 1)]
        claims = [claim(1, "reading", ["R001"], 1), claim(2, "reading", ["R004"], 30), claim(3, "sum", ["C001", "C002"], 31)]
        packet = make_packet({"L01": 1}, rows, claims, ["C003"])
        tension = graph_core.record_tension(packet, typed_weights, common.Meter(100))
        self.assertEqual(tension, {"R001": 0, "R002": 0, "R003": 0, "R004": 90, "R005": 90})
        meter = common.Meter(100)
        self.assertEqual(graph_core.claim_tension(packet, tension, meter), {"C001": 0, "C002": 90, "C003": 90})
        self.assertEqual(meter.used, 4)


class Fairness(unittest.TestCase):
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
            self.assertEqual(result["conflict_detection"]["f1"]["num"], 0, name)


class ConflictTable(unittest.TestCase):
    """The conflict-prioritised table: what it counts as a clash, and what that costs."""

    def test_clashes_by_hand(self):
        """A clash is a gap wider than both stated tolerances together, as in rhizome.typed_weights."""
        rows = [
            record(1, "L01", [5], 10, 1), record(2, "L01", [5], 12, 1),  # 2 apart, 2 allowed: no clash
            record(3, "L01", [5], 13, 0),  # 3 from R001 with 1 allowed, 1 from R002 with 1 allowed: one clash
            record(4, "L01", [6], 40), record(5, "L02", [5], 99),  # other inputs, other law: never compared
            record(6, "L02", [7], 1), record(7, "L02", [7], 2), record(8, "L02", [7], 2),  # two clashes, one match
        ]  # fmt: skip
        packet = make_packet({"L01": 1, "L02": 1}, rows, [claim(1, "reading", ["R001"], 10)])
        meter = common.Meter(100)
        self.assertEqual(dict(table_conflict.clash_counts(packet, meter)), {"L01": 1, "L02": 2})
        self.assertEqual(meter.used, 3 + 3)  # one unit for each pair compared, clash or not
        edges = graph_core.replicate_edges(packet)
        self.assertEqual(len(edges), meter.used)
        self.assertEqual(sum(w == rhizome.CONTESTS for w in rhizome.typed_weights(edges)), 3)

    def test_pairs_beyond_the_allowance_are_not_compared(self):
        rows = [record(i, "L01", [5], 10 * i) for i in range(1, 5)]  # six pairs, all clashing
        packet = make_packet({"L01": 1}, rows, [claim(1, "reading", ["R001"], 10)])
        for limit, counted in ((0, 0), (1, 1), (5, 5), (6, 6), (7, 6)):
            meter = common.Meter(limit)
            self.assertEqual(table_conflict.clash_counts(packet, meter)["L01"], counted)
            self.assertEqual(meter.used, counted)

    def test_it_is_built_from_the_table_and_nothing_from_the_graph(self):
        """Read from its source: the table's search and tracer, no graph code, no weights."""
        source = Path(table_conflict.__file__).read_text("utf-8")
        self.assertIs(table_conflict._search, table._search)
        self.assertIs(table_conflict._tracer, table._tracer)
        for name in ("graph_core", "rhizome", "symbolic", "heapq", "tension"):
            self.assertNotIn(name, source.split('"""', 2)[2], name)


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
