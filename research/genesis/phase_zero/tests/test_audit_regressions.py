"""One test per finding of the independent audit of commit 01173ca.

Written before the fixes. Every test in a class whose name starts with F failed on that
commit; the Controls class passed there and must keep passing, which shows the tests
reject the defect and not everything. The file uses only names that exist in both
versions, so it can still be copied onto 01173ca and run there.
"""

import copy
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from genesis.contract.codec import dumps, sha256
from genesis.evaluator import score as scoring
from genesis.investigators.__main__ import SYSTEMS as SOLVERS
from genesis.runner.sandbox import LIMITS, investigator_files

from .support import child_env, claim, dev_world, packet, record

try:
    from genesis.runner.staging import manifest_header
except ImportError:  # commit 01173ca

    def manifest_header(packet_bytes):
        return {
            "schema": "genesis.run/1",
            "packet_sha256": sha256(packet_bytes),
            "staged_code_sha256": sha256(dumps(investigator_files())),
            "limits": LIMITS,
        }


def with_limits(world, value):
    return {**world, "limits": dict.fromkeys(world["limits"], value)}


class Workspace(unittest.TestCase):
    """A complete, honest set of files for the evaluator, built without the sandbox."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.packet, self.truth = dev_world(1)
        self.packet_bytes = dumps(self.packet)
        self.answers = {name: dumps(solve(self.packet)) for name, solve in SOLVERS.items()}
        self.run = {**manifest_header(self.packet_bytes), "systems": {}}
        for name, answer in self.answers.items():
            self.run["systems"][name] = {
                "outcome": "ok",
                "exit": 0,
                "answer_sha256": sha256(answer),
                "stderr_sha256": sha256(b""),
                "stdin_sha256": sha256(self.packet_bytes),
                "wall_ms": 100,
                "cpu_ms": 90,
                "max_rss_kib": 15000,
            }

    def evaluate(self, *extra):
        """Write everything out and return the evaluator's exit code."""
        folder = Path(tempfile.mkdtemp(dir=self.base))
        (folder / "answers").mkdir()
        (folder / "packet.json").write_bytes(self.packet_bytes)
        (folder / "truth.json").write_bytes(dumps(self.truth))
        for name in self.run["systems"]:
            (folder / f"answers/{name}.json").write_bytes(self.answers.get(name, b""))
            (folder / f"answers/{name}.stderr").write_bytes(b"")
        (folder / "answers/run.json").write_bytes(dumps(self.run))
        done = subprocess.run(
            [sys.executable, "-m", "genesis.evaluator", "--packet", folder / "packet.json", "--truth", folder / "truth.json",
             "--answers-dir", folder / "answers", "--report-dir", folder / "report", *extra],
            env=child_env(), capture_output=True, text=True,
        )  # fmt: skip
        self.assertNotIn("Traceback", done.stderr)
        return done.returncode


class Controls(Workspace):
    def test_honest_files_are_accepted(self):
        self.assertEqual(self.evaluate(), 0)

    def test_changed_answer_is_refused(self):
        self.answers["table"] = self.answers["table"].replace(b'"consistent"', b'"contradictory"', 1)
        self.assertEqual(self.evaluate(), 2)


class F1IncompleteExperiment(Workspace):
    def test_no_investigators(self):
        self.run["systems"] = {}
        self.assertEqual(self.evaluate(), 2)

    def test_one_investigator_missing(self):
        del self.run["systems"]["symbolic"]
        self.assertEqual(self.evaluate(), 2)

    def test_unregistered_investigator(self):
        self.answers["extra"] = self.answers["table"]
        self.run["systems"]["extra"] = dict(self.run["systems"]["table"])
        self.assertEqual(self.evaluate(), 2)

    def test_one_system_saw_another_packet(self):
        self.run["systems"]["graph"]["stdin_sha256"] = "0" * 64
        self.assertEqual(self.evaluate(), 2)

    def test_other_code_was_staged(self):
        self.run["staged_code_sha256"] = "0" * 64
        self.assertEqual(self.evaluate(), 2)

    def test_other_limits_were_declared(self):
        self.run["limits"] = {**self.run["limits"], "cpu_seconds": 3600}
        self.assertEqual(self.evaluate(), 2)

    def test_outcome_contradicts_exit_code(self):
        self.run["systems"]["graph"]["exit"] = 1
        self.assertEqual(self.evaluate(), 2)

    def test_usage_beyond_the_declared_limit(self):
        self.run["systems"]["graph"]["cpu_ms"] = 10 * 60 * 1000
        self.assertEqual(self.evaluate(), 2)


class F2GroundTruth(Workspace):
    def honest_record(self):
        return next(rid for rid, hidden in self.truth["hidden_records"].items() if not hidden["injected"])

    def damage(self, edit):
        self.truth = copy.deepcopy(self.truth)
        edit(self.truth)
        self.assertEqual(self.evaluate(), 2)

    def test_auditors_example(self):
        def edit(truth):
            truth["hidden_laws"] = {}
            truth["hidden_records"][self.honest_record()]["offset"] = 9999

        self.damage(edit)

    def test_all_hidden_laws_removed(self):
        self.damage(lambda truth: truth.update(hidden_laws={}))

    def test_one_hidden_law_removed(self):
        self.damage(lambda truth: truth["hidden_laws"].pop("L01"))

    def test_impossible_offset(self):
        self.damage(lambda truth: truth["hidden_records"][self.honest_record()].update(offset=9999))

    def test_offset_wrong_by_one(self):
        rid = self.honest_record()
        self.damage(lambda truth: truth["hidden_records"][rid].update(offset=truth["hidden_records"][rid]["offset"] + 1))

    def test_hidden_record_removed(self):
        self.damage(lambda truth: truth["hidden_records"].pop(self.honest_record()))

    def test_unknown_field(self):
        self.damage(lambda truth: truth.update(note=1))


class F3WorkAllowance(Workspace):
    def over_budget(self):
        answer = SOLVERS["table"](self.packet)
        limit = max(self.packet["limits"].values())
        if "work_units" in answer:  # commit 01173ca
            answer["work_units"] = limit + 1
        else:
            answer["work"] = {**answer["work"], "inference": limit + 1}
        return dumps(answer)

    def test_over_budget_answer_earns_nothing(self):
        result = scoring.score(self.packet, self.truth, self.over_budget())
        self.assertFalse(result["valid"])
        self.assertEqual(result["rule_recovery"]["accuracy"]["num"], 0)

    def test_evaluator_reports_it(self):
        self.answers["table"] = self.over_budget()
        self.run["systems"]["table"]["answer_sha256"] = sha256(self.answers["table"])
        self.assertEqual(self.evaluate(), 1)


class F4DistinctInputShortcut(unittest.TestCase):
    def test_counting_inputs_does_not_reveal_the_status(self):
        """The auditor's rule: four or fewer distinct inputs means underdetermined."""
        hits = total = 0
        for n in range(1, 7):
            world, truth = dev_world(n)
            for law in world["laws"]:
                inputs = {tuple(r["inputs"]) for r in world["records"] if r["law"] == law["id"]}
                guess = "underdetermined" if len(inputs) <= 4 else "determined"
                hits += guess == truth["reference"]["laws"][law["id"]]["status"]
                total += 1
        self.assertLess(hits / total, 0.7, f"{hits} of {total}")

    def test_category_counts_vary_between_worlds(self):
        counts = set()
        for n in range(1, 7):
            statuses = [law["status"] for law in dev_world(n)[1]["reference"]["laws"].values()]
            counts.add(statuses.count("underdetermined"))
        self.assertGreater(len(counts), 1)


class F5ConfoundedGraphs(unittest.TestCase):
    def test_mechanism_controls_exist(self):
        self.assertLessEqual({"graph", "graph_degree", "rhizome", "rhizome_shuffled"}, set(SOLVERS))


class F6Tracing(unittest.TestCase):
    def test_no_allowance_means_no_tracing(self):
        world, truth = dev_world(1)
        for name, solve in SOLVERS.items():
            with self.subTest(name):
                got = scoring.score(with_limits(world, 0), truth, dumps(solve(with_limits(world, 0))))
                self.assertTrue(got["valid"])
                self.assertEqual(got["traceability"]["exact"]["num"], 0)

    def test_rhizome_tells_equal_length_paths_apart(self):
        """C008 reaches R001 through C006 or C007. C006 also rests on R004, which R005 contests."""
        rows = [record(i, "L01", [x], v) for i, (x, v) in enumerate([(0, 1), (1, 3), (2, 5), (3, 30), (3, 7)], 1)]
        claims = [claim(i, "reading", [f"R{i:03d}"], rows[i - 1]["value"]) for i in range(1, 6)]
        claims += [
            claim(6, "sum", ["C001", "C004"], 31),
            claim(7, "sum", ["C001", "C002"], 4),
            claim(8, "sum", ["C006", "C007"], 35),
        ]
        world = packet({"L01": 1}, rows, claims, ["C008"])
        sources = SOLVERS["rhizome"](world)["claims"]["C008"]["sources"]
        self.assertEqual(set(sources), {"R001", "R002", "R004"})
        self.assertEqual(sources["R001"], ["C008", "C007", "C001", "R001"])


if __name__ == "__main__":
    unittest.main()
