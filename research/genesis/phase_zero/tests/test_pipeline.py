"""The whole benchmark as separate processes, on the public dev seed only."""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from genesis.contract.codec import dumps, loads, sha256

from .support import SYSTEMS, child_env, isolation_expected
from .test_generator import GOLDEN_PACKET, GOLDEN_TRUTH


def module(name, *args, prefix=()):
    return subprocess.run(
        [*prefix, sys.executable, "-m", name, *map(str, args)], env=child_env(), capture_output=True, text=True
    )


@unittest.skipUnless(isolation_expected(), "needs Linux; required in CI")
class Pipeline(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)

    def benchmark(self, name, *extra, prefix=()):
        out, private = self.base / name, self.base / f"{name}-private"
        done = module("genesis.benchmark", "--dev-seed", 1, "--out", out, "--private-dir", private, *extra, prefix=prefix)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn("SOFTWARE VERIFICATION ONLY", done.stdout)
        return out, private

    def test_reproducible_and_identical_inputs(self):
        (one, _), (two, _) = self.benchmark("one"), self.benchmark("two")
        self.assertEqual((one / "report/scores.json").read_bytes(), (two / "report/scores.json").read_bytes())
        run = loads((one / "answers/run.json").read_bytes())
        self.assertEqual(set(run["systems"]), set(SYSTEMS))
        self.assertEqual({s["stdin_sha256"] for s in run["systems"].values()}, {GOLDEN_PACKET})
        self.assertEqual({s["outcome"] for s in run["systems"].values()}, {"ok"})
        for name in SYSTEMS:
            self.assertEqual((one / f"answers/{name}.stderr").read_bytes(), b"")
            self.assertEqual((one / f"answers/{name}.json").read_bytes(), (two / f"answers/{name}.json").read_bytes())

    def test_runs_with_no_network_at_all(self):
        """The full pipeline inside an empty network namespace gives the same scores."""
        self.assertIsNotNone(shutil.which("unshare"))
        (online, _), (offline, _) = self.benchmark("online"), self.benchmark("offline", prefix=["unshare", "-rn"])
        self.assertEqual((online / "report/scores.json").read_bytes(), (offline / "report/scores.json").read_bytes())

    def test_tight_budget_abstains_instead_of_failing(self):
        out, _ = self.benchmark("tight", "--profile", "nothing")
        for name, s in json.loads((out / "report/scores.json").read_bytes())["systems"].items():
            self.assertTrue(s["valid"], name)
            self.assertEqual(s["execution"], {"status": "abstained", "reason": None}, name)
            self.assertEqual(s["work_self_reported"], {"inference": 0, "traversal": 0})

    def test_commitment_is_checked_end_to_end(self):
        out, _ = self.benchmark("committed", "--truth-sha256", GOLDEN_TRUTH)
        self.assertEqual(json.loads((out / "report/scores.json").read_bytes())["truth_commitment"], "matched")
        done = module("genesis.benchmark", "--dev-seed", 1, "--out", self.base / "x", "--private-dir", self.base / "y",
                      "--truth-sha256", "0" * 64)  # fmt: skip
        self.assertEqual(done.returncode, 2)
        self.assertFalse((self.base / "x/report").exists())

    def evaluate(self, out, private, report):
        return module(
            "genesis.evaluator", "--packet", out / "public/packet.json", "--truth", private / "truth.json",
            "--answers-dir", out / "answers", "--report-dir", self.base / report,
        )  # fmt: skip

    def test_evaluator_refuses_tampered_files(self):
        out, private = self.benchmark("base")
        answer = out / "answers/table.json"
        original = answer.read_bytes()
        answer.write_bytes(original.replace(b'"consistent"', b'"contradictory"', 1))
        self.assertEqual(self.evaluate(out, private, "r1").returncode, 2)
        answer.write_bytes(original)

        truth_path = private / "truth.json"
        good_truth = truth_path.read_bytes()
        truth = loads(good_truth)
        truth["packet_sha256"] = "0" * 64
        truth_path.write_bytes(dumps(truth))
        self.assertEqual(self.evaluate(out, private, "r2").returncode, 2)
        truth_path.write_bytes(good_truth)

        # Rewriting only the outcome contradicts the recorded exit code.
        run = loads((out / "answers/run.json").read_bytes())
        run["systems"]["table"]["outcome"] = "crashed"
        (out / "answers/run.json").write_bytes(dumps(run))
        self.assertEqual(self.evaluate(out, private, "r3").returncode, 2)

        # A crashed system is scored as silence even if it printed a good answer first.
        run["systems"]["table"]["exit"] = 1
        (out / "answers/run.json").write_bytes(dumps(run))
        self.assertEqual(self.evaluate(out, private, "r4").returncode, 1)
        scores = json.loads((self.base / "r4/scores.json").read_bytes())
        self.assertEqual(scores["systems"]["table"]["execution"], {"status": "invalid", "reason": "crashed"})
        self.assertTrue(scores["systems"]["graph"]["valid"])

    def test_runner_is_never_given_the_truth(self):
        done = module("genesis.runner", "--help")
        self.assertNotIn("truth", done.stdout)
        self.assertNotIn("private", done.stdout)
        out, _ = self.benchmark("noted")
        self.assertEqual(sha256((out / "public/packet.json").read_bytes()), GOLDEN_PACKET)


if __name__ == "__main__":
    unittest.main()
