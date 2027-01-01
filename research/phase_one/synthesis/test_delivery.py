"""Additional post-freeze verification. No generated worlds or study measurements."""

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from genesis.contract import packet
from genesis.contract.codec import dumps

from .adapter import solve
from .engine import CELLS, Session
from .test_engine import joint


class Delivery(unittest.TestCase):
    def test_staged_adapter_needs_only_public_contract_and_solver(self):
        root = Path(__file__).resolve().parent
        with tempfile.TemporaryDirectory() as tmp:
            stage = Path(tmp)
            shutil.copytree(Path(packet.__file__).parent, stage / "genesis" / "contract",
                            ignore=shutil.ignore_patterns("__pycache__"))
            (stage / "synthesis").mkdir()
            for file in ("__init__.py", "adapter.py", "engine.py", "reasoning.py", "space.py"):
                shutil.copyfile(root / file, stage / "synthesis" / file)
            for policy in CELLS:
                sample = joint(2)
                proc = subprocess.run(
                    [sys.executable, "-B", "-S", "-m", "synthesis.adapter", policy],
                    input=dumps(sample), capture_output=True, check=True, cwd=stage,
                    env={"PYTHONHASHSEED": "23"},
                )
                self.assertEqual(proc.stderr, b"")
                self.assertEqual(proc.stdout, dumps(solve(sample, policy)))

    def test_loss_on_non_source_pair_tightens_without_direct_taint(self):
        # Query two zeros. The two OTHER readings disagree at that input.
        # A rule predicting nonzero would spend both faults on the queried
        # observations and have none left to explain this additional loss.
        sample = joint(2)
        sample["records"][1]["value"] = sample["claims"][1]["value"] = 0
        sample["records"][2]["value"] = sample["claims"][2]["value"] = 1
        sample["claims"][3]["value"] = 0
        sample["records"].append(dict(sample["records"][0], id="R004"))
        self.assertEqual(solve(sample, "100")["claims"]["C004"]["status"], "unresolved")
        report = Session(sample, "110", public=True).run()
        self.assertEqual(report.answer["claims"]["C004"]["status"], "sound")
        state = report.states["L01"]
        self.assertEqual(state.reserved, (("R003", "R004"),))
        why = state.exclusion(state.counts.index.rules.index(("affine", (0, 1))))
        self.assertEqual([r.id for r in why["checked_misses"]], ["R001", "R002"])
        self.assertTrue(why["excluded"])
        self.assertEqual(len(why["unavoidable"]), 1)

    def test_correction_invalidates_same_id_even_if_value_did_not_change(self):
        sample = joint()
        session = Session(sample, "111", scenario=1)
        before = session.run()
        self.assertEqual(before.answer["records"]["R002"], "contradictory")
        rows = [dict(row) for row in sample["records"]]
        rows[1]["tolerance"] = 1
        after = session.run(rows)
        self.assertEqual(after.answer["work"]["inference"], 1)
        self.assertEqual(after.answer["records"]["R002"], "consistent")
        self.assertEqual(after.withdrawn["R002"]["prior"], "contradictory")
        self.assertEqual(before.states["L01"].rows["R002"].tolerance, 0)
        rows[1]["inputs"] = [1]
        revised = session.run(rows)
        fresh = Session(sample, "110", scenario=1).run(rows)
        self.assertEqual(revised.answer["work"]["inference"], 1)
        self.assertEqual(revised.answer["claims"], fresh.answer["claims"])
        self.assertEqual(revised.states["L01"].outer, fresh.states["L01"].outer)
