"""Deterministic certificate, intervention, budget and ablation tests."""

import itertools
import subprocess
import sys
import unittest
from copy import deepcopy
from unittest.mock import patch

from genesis.contract.codec import ContractError, dumps
from genesis.contract.families import enumerate_family, predict, signature
from genesis.contract.packet import PACKET_SCHEMA, task_for
from genesis.oracle.version_space import analyse

from .adapter import solve
from .engine import CELLS, Session
from .reasoning import Work, conflicts, disjoint
from .space import Counts, Index, Observation
from .stream import assess, events, reference
from .test_stream import fixture


def joint(inference=3, traversal=100):
    return {
        "schema": PACKET_SCHEMA,
        "task": task_for(["affine"]),
        "laws": [{"id": "L01", "arity": 1}],
        "records": [
            dict(id=f"R00{i}", law="L01", inputs=[0], value=v, tolerance=0)
            for i, v in enumerate((0, 1, 0), 1)
        ],
        "claims": [
            dict(id=f"C00{i}", op="reading", derived_from=[f"R00{i}"], mentions=[], value=v)
            for i, v in enumerate((0, 1, 0), 1)
        ] + [dict(id="C004", op="sum", derived_from=["C001", "C002"], mentions=["C003"], value=1)],
        "queries": ["C004"],
        "limits": {"inference": inference, "traversal": traversal},
    }


class Certificates(unittest.TestCase):
    def test_extensional_index_and_scalar_agreement(self):
        index = Index(1, ["affine", "quadratic"])
        n = sum(1 for name in ("affine", "quadratic") for _ in enumerate_family(name))
        self.assertLess(len(index.rules), n)
        self.assertEqual(len(index.rules), len({signature(*rule) for rule in index.rules}))
        for x, y, tolerance in [(1, 5, 1), (0, -1000, 0), (8, 0, 400), (9, 0, 0)]:
            r = Observation("R001", "L01", (x,), y, tolerance)
            expected = sum(1 << i for i, (f, p) in enumerate(index.rules)
                           if abs(predict(f, p, [x]) - y) <= tolerance)
            self.assertEqual(index.match(r), expected)

    def test_inverse_even_far_above_limit(self):
        ix = Index(1, ["affine"])
        counts = Counts(ix)
        rows = [Observation.read(r) for r in fixture()["records"][:8]]
        for r in rows:
            counts.add(r, ix.match(r))
        for i in (5, 0, 7, 1, 3, 2, 6, 4):
            counts.drop(rows[i].id)
            for k in range(4):
                expected = sum(1 << j for j in range(len(ix.rules)) if len(counts.misses(j)) <= k)
                self.assertEqual(counts.at_most(k), expected)
        self.assertEqual(counts.buckets, [ix.all])

    def test_every_prefix_of_small_world(self):
        # Compare every binary three-row fixture and every prefix length.
        packet = joint()
        for values in itertools.product((0, 1), repeat=3):
            for r, c, v in zip(packet["records"], packet["claims"], values):
                r["value"] = c["value"] = v
            packet["claims"][-1]["value"] = sum(values[:2])
            ref = analyse(packet)
            for cap in range(4):
                packet["limits"]["inference"] = cap
                for policy in ("000", "010", "100", "110"):
                    answer = solve(packet, policy)
                    tag = answer["claims"]["C004"]["status"]
                    self.assertIn(tag, ("unresolved", ref["claims"]["C004"]["status"]))
                    for rid, status in answer["records"].items():
                        self.assertIn(status, ("unresolved", ref["records"][rid]))

    def test_local_ambiguity_is_not_joint_agreement(self):
        for policy in CELLS:
            answer = solve(joint(), policy)
            self.assertEqual(set(answer["records"].values()), {"undetermined"})
            self.assertEqual(answer["claims"]["C004"]["status"], "tainted")
            self.assertEqual(set(answer["claims"]["C004"]["sources"]), {"R001", "R002"})

    def test_disjoint_bound_never_charges_a_shared_outlier_twice(self):
        rows = {r["id"]: Observation.read(r) for r in joint()["records"]}
        work = Work({"inference": 0, "traversal": 3})
        pairs = list(conflicts(rows, work))
        self.assertEqual(len(pairs), 2)
        self.assertEqual(len(list(disjoint(pairs, set(rows)))), 1)
        self.assertEqual(list(disjoint(pairs, set(rows) - {"R002"})), [])
        self.assertEqual(work.used["traversal"], 3)
        rows["R002"] = Observation("R002", "L01", (0,), 1, 1)
        self.assertFalse(list(conflicts(rows, Work({"traversal": 3}))))

    def test_partial_proof_and_constraint_do_real_separate_work(self):
        for policy in CELLS:
            for cap in (0, 2):
                report = Session(joint(cap), policy, public=True).run()
                claim = report.answer["claims"]["C004"]
                expected = policy[1] == "1" or (policy[0] == "1" and cap == 2)
                self.assertEqual(claim["status"] == "tainted", expected)
                self.assertEqual(report.answer["work"]["traversal"], 7 if policy[1] == "1" else 4)
                self.assertEqual(report.answer["work"]["inference"], cap)
        with patch("synthesis.engine.conflicts", side_effect=AssertionError), \
             patch("synthesis.engine.dynamic_choice", side_effect=AssertionError):
            solve(joint(), "000")
        with patch("synthesis.engine.fixed_order", side_effect=AssertionError):
            solve(joint(), "100")

    def test_interrupted_trace_and_zero_budgets(self):
        for policy in CELLS:
            for cap in range(4):
                answer = solve(joint(0, cap), policy)
                self.assertEqual(answer["claims"]["C004"], {"status": "unresolved", "sources": {}})
                self.assertEqual(answer["work"], {"inference": 0, "traversal": cap})
                self.assertEqual(answer["laws"]["L01"], {"status": "unresolved"})

    def test_scenario_is_never_a_public_answer(self):
        packet = joint()
        del packet["task"]["max_faults_per_law"]
        with self.assertRaises(ContractError):
            solve(packet)
        unknown = Session(packet).run()
        self.assertEqual(unknown.explain("C004")["kind"], "insufficient evidence")
        self.assertEqual(set(unknown.answer["records"].values()), {"unresolved"})
        self.assertIn("leading hypothesis", unknown.explain("L01")["dependencies"]["L01"])
        self.assertTrue(unknown.explain("L01")["dependencies"]["L01"]["conflicts"])
        invalid = Session(packet, scenario=0).run()
        self.assertTrue(invalid.explain("L01")["dependencies"]["L01"]["contradiction"])
        self.assertEqual(invalid.answer["claims"]["C004"]["status"], "unresolved")
        assumed = Session(packet, scenario=1).run()
        self.assertEqual(assumed.explain("R002")["kind"], "conditional")
        self.assertEqual(assumed.answer["records"]["R002"], "contradictory")
        self.assertEqual(Session(joint(), public=True).run().explain("R002")["kind"], "proven")
        for k in (True, -1, 1.3):
            with self.assertRaises(ValueError):
                Session(packet, scenario=k)

    def test_exact_exclusion_reason_and_resurrection(self):
        packet = joint()
        session = Session(packet, scenario=1)
        before = session.run()
        state = before.states["L01"]
        ordinal = state.counts.index.rules.index(("affine", (0, 1)))
        reason = state.exclusion(ordinal)
        self.assertTrue(reason["excluded"])
        self.assertEqual({r.id for r in reason["checked_misses"]}, {"R001", "R003"})
        after = session.run(packet["records"][:2])
        self.assertFalse(after.states["L01"].exclusion(ordinal)["excluded"])
        self.assertTrue(after.restored["L01"] & (1 << ordinal))
        self.assertEqual(after.withdrawn["R002"]["prior"], "contradictory")
        self.assertEqual(state.exclusion(ordinal), reason)

    def test_switch_isolation_and_stream_oracle(self):
        packet = fixture()
        snapshots = list(events(packet))
        refs = reference(packet, snapshots)
        for policy in CELLS + ("view",):
            session = Session(packet, policy, scenario=packet["task"]["max_faults_per_law"])
            prior = None
            for step, ((_, rows), ref) in enumerate(zip(snapshots, refs)):
                report = session.run(rows)
                answer = report.answer
                scores = assess(ref, answer, sorted(report.withdrawn), prior)
                self.assertEqual((scores["wrong"], scores["missing"]), (0, 0))
                prior = answer
                self.assertEqual(bool(session.retained), policy.endswith("1"))
                self.assertEqual(bool(session.cached), policy == "view")
                expected = (11, 1, 1, 0, 1, 0)[step] if policy.endswith("1") or policy == "view" else len(rows)
                self.assertEqual(answer["work"]["inference"], expected)

    def test_public_sessions_are_one_shot_and_snapshot_the_input(self):
        for policy in (*CELLS, "view"):
            packet = joint()
            session = Session(packet, policy, public=True)
            packet["limits"]["inference"] = 0
            self.assertEqual(session.run().answer["work"]["inference"], 3)
            with self.assertRaises(ValueError):
                session.run()

    def test_stream_conditional_taint_requires_all_laws_feasible(self):
        packet = fixture()
        packet["claims"][2].update(derived_from=["C001", "C004"], value=4)
        # The cross-law query cannot be decided from a contradictory R009
        # when L01 has no model. A public promise would be invalid here.
        rows = packet["records"] + [dict(packet["records"][0], id="R012", value=999)]
        rows += [dict(rows[-2], id=f"R0{i}", value=3) for i in (13, 14)]
        rows[8] = dict(rows[8], value=500)
        report = Session(packet, scenario=2).run(rows)
        self.assertEqual(report.answer["records"]["R009"], "contradictory")
        self.assertEqual(report.answer["claims"]["C003"]["status"], "unresolved")

    def test_packet_adapter_roundtrip_and_honest_check_count(self):
        packet = fixture()
        original = deepcopy(packet)
        with patch.object(Index, "match", autospec=True, side_effect=Index.match) as check:
            answer = solve(packet, "111")
            self.assertEqual(check.call_count, answer["work"]["inference"])
        self.assertEqual(packet, original)
        replay = subprocess.check_output([sys.executable, "-m", "synthesis.adapter", "111"], input=dumps(packet))
        self.assertEqual(replay, dumps(answer))
        with self.assertRaises(ValueError):
            solve(packet, "0100")


if __name__ == "__main__":
    unittest.main()
