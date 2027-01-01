"""The full competitor: packet in, answer out, judged by the official scorer."""

import unittest

from genesis.contract.answer import validate_answer
from genesis.contract.codec import dumps
from genesis.contract.packet import validate_packet
from genesis.evaluator.score import score
from genesis.generator.world import generate
from genesis.private.config import make_config

from ..schedule import static_order
from ..solver import ARMS, Case, solve
from .support import claim, packet as build, record

WORLDS = [(1, "baseline"), (2, "faults-max"), (3, "open-common"), (4, "chains-deep"), (5, "faults-none")]


def world(seed, profile):
    return generate(f"dev:{seed}", make_config(profile))


def capped(packet, share):
    limits = {**packet["limits"], "inference": len(packet["records"]) * share // 100}
    return validate_packet({**packet, "limits": limits})


def wrong(packet, truth, answer):
    """Every committed item that differs from the official reference."""
    reference, out = truth["reference"], []
    for lid, law in answer["laws"].items():
        if law["status"] not in ("unresolved", reference["laws"][lid]["status"]):
            out.append(lid)
    out += [r for r, v in answer["records"].items() if v not in ("unresolved", reference["records"][r])]
    for cid, c in answer["claims"].items():
        if c["status"] not in ("unresolved", reference["claims"][cid]["status"]):
            out.append(cid)
        if c["sources"] and sorted(c["sources"]) != reference["claims"][cid]["sources"]:
            out.append(cid + " sources")
    return out


class FullAllowance(unittest.TestCase):
    def test_everything_is_resolved_and_right(self):
        for seed, profile in WORLDS:
            with self.subTest(seed=seed, profile=profile):
                packet, truth = world(seed, profile)
                answer = validate_answer(packet, solve(packet))
                result = score(packet, truth, dumps(answer), b"", "ok")
                self.assertTrue(result["valid"], result.get("problem"))
                for part, metric in (("rule_recovery", "accuracy"), ("conflict_detection", "label_accuracy"),
                                     ("traceability", "exact"), ("traceability", "claim_status_accuracy")):
                    got = result[part][metric]
                    self.assertEqual(got["num"], got["den"], (part, metric))

    def test_each_record_is_checked_once(self):
        packet, _ = world(1, "baseline")
        self.assertEqual(solve(packet)["work"]["inference"], len(packet["records"]))


class RecordBudget(unittest.TestCase):
    def test_partial_answers_are_never_wrong(self):
        for seed, profile in WORLDS:
            packet, truth = world(seed, profile)
            for share in (0, 10, 25, 50, 75):
                trial = capped(packet, share)
                for arm in ARMS:
                    with self.subTest(seed=seed, share=share, arm=arm):
                        answer = validate_answer(trial, solve(trial, arm))
                        self.assertEqual(wrong(trial, truth, answer), [])
                        for kind, used in answer["work"].items():
                            self.assertLessEqual(used, trial["limits"][kind])
                        self.assertTrue(score(trial, truth, dumps(answer), b"", "ok")["valid"])

    def test_every_arm_settles_something_at_three_quarters(self):
        packet, _ = world(1, "baseline")
        for arm in ARMS:
            claims = solve(capped(packet, 75), arm)["claims"].values()
            self.assertTrue(any(c["status"] != "unresolved" for c in claims), arm)

    def test_static_order_does_not_depend_on_values(self):
        packet, _ = world(1, "baseline")
        orders = []
        for shift in (0, 3):
            changed = {**packet, "records": [{**r, "value": r["value"] + shift} for r in packet["records"]]}
            orders.append(static_order(Case(changed), 50))
        self.assertEqual(*orders)
        self.assertEqual(sorted(orders[0]), sorted(r["id"] for r in packet["records"]))

    def test_static_order_opens_with_the_best_affordable_set_of_laws(self):
        """Three laws of 3, 3 and 4 records. Queries: two on A, one on B, three on C and A together.

        With 6 reads A and B settle three queries. With 7 reads A and C settle five.
        """
        records = [record(10 * i + j, law, [j], j) for i, (law, n) in enumerate((("L01", 3), ("L02", 3), ("L03", 4)))
                   for j in range(1, n + 1)]
        claims = [claim(1, "reading", ["R001"], 1), claim(2, "reading", ["R002"], 2),
                  claim(3, "reading", ["R011"], 1), claim(4, "reading", ["R021"], 1)]
        claims += [claim(5, "sum", ["C001", "C002"], 3), claim(6, "sum", ["C001", "C004"], 2),
                   claim(7, "max", ["C001", "C004"], 1), claim(8, "min", ["C002", "C004"], 1)]
        case = Case(build({"L01": 1, "L02": 1, "L03": 1}, records, claims, ["C001", "C003", "C005", "C006", "C007", "C008"]))
        opening = {budget: {case.law_of[r] for r in static_order(case, budget)[:budget]} for budget in (6, 7)}
        self.assertEqual(opening, {6: {"L01", "L02"}, 7: {"L01", "L03"}})

    def test_a_budgeted_run_is_deterministic(self):
        packet, _ = world(2, "baseline")
        for arm in ARMS:
            self.assertEqual(dumps(solve(capped(packet, 50), arm)), dumps(solve(capped(packet, 50), arm)))

    def test_adaptive_can_stop_when_every_query_is_settled(self):
        packet, truth = world(1, "baseline")
        answer = solve(packet, "adaptive", settle=True)
        self.assertEqual(wrong(packet, truth, answer), [])
        self.assertTrue(all(c["status"] != "unresolved" for c in answer["claims"].values()))
        self.assertLess(answer["work"]["inference"], len(packet["records"]))


class TraversalBudget(unittest.TestCase):
    def test_short_allowance_leaves_queries_out_but_not_wrong(self):
        packet, truth = world(1, "baseline")
        limits = {**packet["limits"], "traversal": packet["limits"]["traversal"] // 50}
        trial = validate_packet({**packet, "limits": limits})
        answer = solve(trial)
        self.assertEqual(wrong(trial, truth, answer), [])
        self.assertLessEqual(answer["work"]["traversal"], limits["traversal"])


class SandboxEntry(unittest.TestCase):
    def test_runs_alone_in_the_official_sandbox(self):
        from ..staging import run

        packet, _ = world(1, "baseline")
        result = run(dumps(packet), "adaptive")
        self.assertEqual(result["outcome"], "ok", result["stderr"])
        self.assertEqual(result["stdout"], dumps(solve(packet)))


if __name__ == "__main__":
    unittest.main()
