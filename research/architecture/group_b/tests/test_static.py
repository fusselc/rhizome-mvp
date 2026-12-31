import unittest
from unittest import mock

from genesis.contract.codec import dumps
from genesis.evaluator.score import score
from genesis.generator.world import generate
from genesis.investigators import graph, table

from lab import static

WORLDS = {}


def world(seed):
    if seed not in WORLDS:
        WORLDS[seed] = generate(f"dev:{seed}")
    return WORLDS[seed]


def rec(rid, x, value, tolerance=0, law="L01"):
    return {"id": rid, "law": law, "inputs": [x], "value": value, "tolerance": tolerance}


def perfect(packet, truth, answer):
    s = score(packet, truth, dumps(answer))
    return s["valid"] and all(
        s[part][metric]["value"] in (1, None)
        for part, metric in (
            ("rule_recovery", "accuracy"),
            ("conflict_detection", "label_accuracy"),
            ("traceability", "exact"),
            ("traceability", "claim_status_accuracy"),
        )
    )


class ContestedSites(unittest.TestCase):
    def test_one_odd_record_costs_one(self):
        inside, loss = static.contested([rec("R1", 3, 5), rec("R2", 3, 5), rec("R3", 3, 9), rec("R4", 4, 1)])
        self.assertEqual((inside, loss), ({"R1", "R2", "R3"}, 1))

    def test_three_way_disagreement_costs_two(self):
        self.assertEqual(static.contested([rec("R1", 3, 1), rec("R2", 3, 5), rec("R3", 3, 9)])[1], 2)

    def test_losses_add_up_over_sites(self):
        rows = [rec("R1", 3, 1), rec("R2", 3, 5), rec("R3", 4, 1), rec("R4", 4, 7)]
        self.assertEqual(static.contested(rows)[1], 2)

    def test_a_gap_within_tolerance_is_no_contest(self):
        self.assertEqual(static.contested([rec("R1", 3, 5, 1), rec("R2", 3, 7, 1)]), (set(), 0))

    def test_pairwise_compatible_needs_a_common_value(self):
        # 4..6 and 6..8 meet only at 6; adding 5 exactly makes one of the three wrong.
        self.assertEqual(static.contested([rec("R1", 3, 5, 1), rec("R2", 3, 7, 1), rec("R3", 3, 5)])[1], 1)


class PublishedBaselines(unittest.TestCase):
    """The factorial's reference cells must be the published systems, not lookalikes."""

    def test_flat_id_cells_are_the_published_systems(self):
        for seed in (2001, 2002):
            packet, _ = world(seed)
            self.assertEqual(static.solve(packet, "table", "id", "flat"), table.solve(packet))
            self.assertEqual(static.solve(packet, "graph", "id", "flat"), graph.solve(packet))


class Exactness(unittest.TestCase):
    def test_every_cell_is_exact_at_full_allowance(self):
        for seed in (2001, 2002, 2003):
            packet, truth = world(seed)
            for cell in static.CELLS:
                with self.subTest(seed=seed, cell=cell):
                    self.assertTrue(perfect(packet, truth, static.solve(packet, *cell)))

    def test_the_gate_notices_an_unsound_bound(self):
        """Positive control: claim one fault more than the clashes prove, and answers break."""
        real = static.contested

        def overstated(records):
            inside, loss = real(records)
            return inside, loss + 1

        with mock.patch.object(static, "contested", overstated):
            for core in static.CORES:
                broken = [not perfect(*world(s), static.solve(world(s)[0], core, "id", "constraint")) for s in (2001, 2002, 2003)]
                self.assertTrue(any(broken), core)

    def test_tight_allowance_is_respected(self):
        packet, truth = world(2001)
        tight = {**packet, "limits": {**packet["limits"], "inference": packet["limits"]["inference"] // 50}}
        for cell in static.CELLS:
            answer = static.solve(tight, *cell)
            self.assertLessEqual(answer["work"]["inference"], tight["limits"]["inference"])
            wrong = set(score(tight, truth, dumps(answer))["rule_recovery"]["verdicts"].values())
            self.assertLessEqual(wrong, {"correct", "unresolved"})


class Mechanism(unittest.TestCase):
    def work(self, rows, core, bound):
        packet = {"task": world(2001)[0]["task"], "limits": {"inference": 10**9, "traversal": 10**9}, "claims": [],
                  "queries": [], "laws": [{"id": "L01", "arity": 1}], "records": rows}  # fmt: skip
        return static.solve(packet, core, "id", bound)["work"]

    def test_without_clashes_all_bounds_do_the_same_inference(self):
        rows = [rec(f"R{x}", x, 2 * x + 1) for x in range(8)]
        for core in static.CORES:
            self.assertEqual(len({self.work(rows, core, b)["inference"] for b in static.BOUNDS}), 1, core)

    def test_a_clash_tightens_the_bound(self):
        rows = [rec(f"R{x}", x, 2 * x + 1) for x in range(8)] + [rec("R8", 7, 40)]
        for core in ("early", "graph"):
            self.assertLess(self.work(rows, core, "constraint")["inference"], self.work(rows, core, "reorder")["inference"], core)

    def test_looking_for_clashes_is_charged(self):
        rows = [rec("R1", 1, 1), rec("R2", 1, 1), rec("R3", 1, 1), rec("R4", 2, 1)]
        self.assertEqual(self.work(rows, "early", "flat")["traversal"], 0)
        self.assertEqual(self.work(rows, "early", "constraint")["traversal"], 3)


class Spread(unittest.TestCase):
    """Added before the freeze: a conventional row order that ignores conflict."""

    def test_distinct_inputs_come_before_replicates(self):
        rows = [rec("R1", 5, 1), rec("R2", 5, 1), rec("R3", 6, 1), rec("R4", 5, 1), rec("R5", 6, 1)]
        self.assertEqual([r["id"] for r in static.spread(rows)], ["R1", "R3", "R2", "R5", "R4"])

    def test_spread_cells_are_exact(self):
        for seed in (2001, 2002, 2003):
            packet, truth = world(seed)
            for cell in static.SPREAD_CELLS:
                with self.subTest(seed=seed, cell=cell):
                    self.assertTrue(perfect(packet, truth, static.solve(packet, *cell)))


class Order(unittest.TestCase):
    packet = {
        "task": None,
        "laws": [{"id": "L01", "arity": 1}, {"id": "L02", "arity": 1}, {"id": "L03", "arity": 2}],
        "records": [rec("R1", 1, 1), rec("R2", 2, 2), rec("R3", 3, 3), rec("R4", 4, 3)]
        + [rec("R5", 1, 1, law="L02"), rec("R6", 1, 9, law="L02"), rec("R7", 2, 3, law="L02")]
        + [{**rec(f"R1{i}", 1, 1, law="L03"), "inputs": [1, i]} for i in range(4)],
    }

    def test_orders(self):
        packet = {**self.packet, "task": world(2001)[0]["task"]}
        self.assertEqual(static.law_order(packet, "id"), ["L01", "L02", "L03"])
        self.assertEqual(static.law_order(packet, "clash"), ["L02", "L01", "L03"])
        self.assertEqual(static.law_order(packet, "cheap"), ["L03", "L02", "L01"])


if __name__ == "__main__":
    unittest.main()
