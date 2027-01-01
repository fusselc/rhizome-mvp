"""One test per finding of the second independent audit, of commit 46864a7.

Written before the fixes. Every test in a class whose name starts with S failed on that
commit. Two kinds of class passed there and must keep passing: Controls, which shows that
the tests reject the defect and not everything, and KnownLimits, which records what is
still not enforced. The file uses only names that exist in both versions, so it can be
copied onto 46864a7 and run there.

Worlds come from public development seeds, from the published synthetic seed below, or
are written out by hand.
"""

import contextlib
import copy
import hashlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from genesis import characterize
from genesis.contract.codec import dumps, sha256
from genesis.contract.packet import SYSTEMS as REGISTERED
from genesis.evaluator.__main__ import main as evaluator_main
from genesis.evaluator import score as scoring
from genesis.evaluator.score import IntegrityError
from genesis.generator.world import MAX_DESIGNS, generate
from genesis.investigators.__main__ import SYSTEMS as SOLVERS
from genesis.private.config import make_config
from genesis.runner.staging import LIMITS, manifest_header

from .support import child_env, claim, packet as make_packet, record

SYNTHETIC = "private:" + "0123456789abcdef" * 4  # published here, so never a real private seed
ORIGINAL_SIX = {  # SHA-256 over each system's answers to dev seeds 1, 2 and 3, taken at 46864a7
    "table": "ec655b797c8d5af1503ea36569955c80c9dee90ca05d85a3127ac40a3f74fda6",
    "symbolic": "89c62424aeede074a3bad97e564e45db2707bd029944ae0ca6d9d53efef328bf",
    "graph": "e0db1c486b8e2a4587bb918d3f759c4fb0a459b25a949488005f4479c336accc",
    "graph_degree": "b715dda3c52084d72d30de590864c4ac6cddecaa28c098b1e57acdb130d99b47",
    "rhizome": "8a657d8d53564ef711c97dcbf0bf3a3811c870e19e2bb168172b1051fd558bd1",
    "rhizome_shuffled": "71f71d7a80051f1cfd29ab59299e39eb4d570280b98fa8f181f9fcae04e5203e",
}
_WORLDS, _ANSWERS = {}, {}


def world(seed="dev:1", profile="baseline", **settings):
    key = (seed, profile, dumps(settings))
    if key not in _WORLDS:
        _WORLDS[key] = generate(seed, make_config(profile, **settings))
    return _WORLDS[key]


def honest_answers(packet):
    key = sha256(dumps(packet))
    if key not in _ANSWERS:
        _ANSWERS[key] = {name: dumps(solve(packet)) for name, solve in SOLVERS.items()}
    return dict(_ANSWERS[key])


def manifest(packet_bytes, answers):
    """What an honest runner would have written, with made-up resource figures."""
    entry = {"outcome": "ok", "exit": 0, "stderr_sha256": sha256(b""), "stdin_sha256": sha256(packet_bytes)}
    usage = {"wall_ms": 100, "cpu_ms": 90, "max_rss_kib": 15000}
    systems = {name: {**entry, **usage, "answer_sha256": sha256(answer)} for name, answer in answers.items()}
    return {**manifest_header(packet_bytes), "systems": systems}


def silent(packet):
    return {"table": (dumps(scoring.empty_answer(packet)), b"", "ok")}


class Files(unittest.TestCase):
    """Honest evaluator inputs for one world, built without the sandbox."""

    seed, profile = "dev:1", "baseline"

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.packet, self.truth = copy.deepcopy(world(self.seed, self.profile))
        self.raw = dumps(self.packet)
        self.answers = honest_answers(self.packet)

    def changed(self, **settings):
        truth = copy.deepcopy(self.truth)
        truth["config"].update(settings)
        return truth

    def refused(self, truth, packet=None):
        """The consistency checks alone must refuse these files, and for a reason they name."""
        with self.assertRaises(IntegrityError) as caught:
            scoring.check_truth(dumps(packet) if packet else self.raw, dumps(truth))
        self.assertNotIn("unexpected", str(caught.exception))

    def write(self, truth=None):
        folder = Path(tempfile.mkdtemp(dir=self.base))
        (folder / "answers").mkdir()
        (folder / "packet.json").write_bytes(self.raw)
        (folder / "truth.json").write_bytes(dumps(self.truth if truth is None else truth))
        for name, answer in self.answers.items():
            (folder / f"answers/{name}.json").write_bytes(answer)
            (folder / f"answers/{name}.stderr").write_bytes(b"")
        (folder / "answers/run.json").write_bytes(dumps(manifest(self.raw, self.answers)))
        return folder

    def evaluate(self, folder, *extra, **paths):
        """Run the evaluator process. A traceback is never an acceptable way to refuse."""
        where = {"packet": folder / "packet.json", "truth": folder / "truth.json", "report-dir": folder / "report"} | paths
        args = [arg for key, value in where.items() for arg in (f"--{key}", str(value))]
        done = subprocess.run(
            [sys.executable, "-m", "genesis.evaluator", *args, "--answers-dir", str(folder / "answers"), *extra],
            env=child_env(), capture_output=True, text=True,
        )  # fmt: skip
        self.assertNotIn("Traceback", done.stderr)
        self.assertNotIn("unexpected", done.stderr)
        return done


class Controls(Files):
    def test_honest_files_are_accepted(self):
        folder = self.write()
        self.assertEqual(self.evaluate(folder).returncode, 0)
        self.assertTrue((folder / "report/scores.json").exists())

    def test_honest_worlds_of_every_shape_are_accepted(self):
        """No setting may be held to more than it makes certain, or real worlds would be refused."""
        shapes = [(name, {}) for name in ("records-few", "rules-few", "noise-none", "noise-most", "faults-none",
                                          "faults-max", "chains-flat", "chains-deep", "chains-wide", "nothing")]  # fmt: skip
        shapes += [("baseline", {"open_percent": [0, 0]}), ("baseline", {"open_percent": [100, 100]})]
        for profile, settings in shapes:
            for seed in ("dev:1", "dev:2"):
                with self.subTest(profile=profile, settings=settings, seed=seed):
                    packet, truth = world(seed, profile, **settings)
                    scoring.check_truth(dumps(packet), dumps(truth))
                    scoring.score_all(dumps(packet), dumps(truth), silent(packet))

    def test_the_original_six_investigators_answer_as_before(self):
        for name, expected in ORIGINAL_SIX.items():
            digest = hashlib.sha256()
            for n in (1, 2, 3):
                digest.update(dumps(SOLVERS[name](world(f"dev:{n}")[0])))
            self.assertEqual(digest.hexdigest(), expected, name)

    def test_the_one_step_wrapper_offers_no_confirmatory_mode(self):
        """It makes the world and scores it in one go, so no hash can have been kept elsewhere first."""
        done = subprocess.run(
            [sys.executable, "-m", "genesis.benchmark", "--dev-seed", "1", "--mode", "confirmatory",
             "--out", str(self.base / "out"), "--private-dir", str(self.base / "private")],
            env=child_env(), capture_output=True, text=True,
        )  # fmt: skip
        self.assertEqual(done.returncode, 2)
        self.assertFalse((self.base / "out").exists() or (self.base / "private").exists())


class KnownLimits(Files):
    """Still true after this pass. Each test must be rewritten the day its limit is removed."""

    def test_under_reported_work_is_accepted_and_earns_full_marks(self):
        """Do all the work, report none, and be scored as if the allowance had been kept.

        Synthetic fixture: the table baseline's answer under the full allowance, with its
        counters set to zero afterwards, handed in for the same world with no allowance.
        """
        starved, truth = world("dev:1", "nothing")
        self.assertEqual(starved["limits"], {"inference": 0, "traversal": 0})
        honest = scoring.score(starved, truth, dumps(SOLVERS["table"](starved)))
        self.assertEqual(honest["execution"]["status"], "abstained")
        self.assertEqual(honest["rule_recovery"]["accuracy"]["num"], 0)

        answer = SOLVERS["table"](self.packet)
        self.assertGreater(min(answer["work"].values()), 0)
        answer["work"] = {"inference": 0, "traversal": 0}
        cheat = scoring.score(starved, truth, dumps(answer))
        self.assertTrue(cheat["valid"])
        self.assertEqual(cheat["execution"], {"status": "answered", "reason": None})
        for section, metric in (("rule_recovery", "accuracy"), ("traceability", "exact"), ("conflict_detection", "f1")):
            self.assertEqual(cheat[section][metric]["value"], 1.0)

        # The same through the evaluator process: exit code 0, nothing flagged.
        self.packet, self.truth, self.raw = starved, truth, dumps(starved)
        self.answers = honest_answers(starved) | {"table": dumps(answer)}
        folder = self.write()
        self.assertEqual(self.evaluate(folder).returncode, 0)
        table = json.loads((folder / "report/scores.json").read_bytes())["systems"]["table"]
        self.assertEqual((table["execution"]["status"], table["rule_recovery"]["accuracy"]["value"]), ("answered", 1.0))

    def test_settings_that_give_the_same_world_cannot_be_told_apart_without_the_hash(self):
        """For dev seed 1, faults drawn from 20 to 61 percent give the very world that 20 to 60 gives."""
        other = generate("dev:1", make_config(fault_percent=[20, 61]))
        self.assertEqual(dumps(other[0]), self.raw)
        self.assertNotEqual(dumps(other[1]), dumps(self.truth))
        relabelled = self.changed(fault_percent=[20, 61])
        self.assertEqual(dumps(relabelled), dumps(other[1]))
        scoring.score_all(self.raw, dumps(relabelled), silent(self.packet))
        with self.assertRaises(IntegrityError):
            scoring.score_all(self.raw, dumps(relabelled), silent(self.packet), sha256(dumps(self.truth)))


class S1SettingsIntegrity(Files):
    def facts(self):
        rows = {law["id"]: [r for r in self.packet["records"] if r["law"] == law["id"]] for law in self.packet["laws"]}
        counts = [len(mine) for mine in rows.values()]
        inputs = [len({tuple(r["inputs"]) for r in mine}) for mine in rows.values()]
        return counts, inputs

    def test_settings_that_cannot_have_made_this_packet(self):
        counts, inputs = self.facts()
        hidden = self.truth["hidden_laws"].values()
        statuses = {law["status"] for law in self.truth["reference"]["laws"].values()}
        fan_in = {len(c["derived_from"]) for c in self.packet["claims"] if c["op"] != "reading"}
        # Dev seed 1 must show both sides of everything tested, or a case below would be empty.
        self.assertEqual({r["tolerance"] for r in self.packet["records"]}, {0, 1})
        self.assertEqual((min(h["faults"] for h in hidden), max(h["faults"] for h in hidden)), (0, 2))
        self.assertEqual(statuses, {"determined", "underdetermined"})
        self.assertEqual(fan_in, {2, 3})
        self.assertEqual(self.truth["config"]["layers"], [24, 12, 6])
        cases = {
            "more records than allowed": {"records": [3, max(counts) - 1]},
            "fewer records than allowed": {"records": [min(counts) + 1, 60]},
            "more distinct inputs than allowed": {"inputs": [2, max(inputs) - 1]},
            "fewer distinct inputs than allowed": {"inputs": [min(inputs) + 1, 10]},
            "one layer fewer": {"layers": [24, 12]},
            "one layer more": {"layers": [24, 12, 5, 1]},
            "another layer size": {"layers": [24, 12, 5]},
            "the same claims in other layers": {"layers": [12, 24, 6]},
            "one flat layer": {"layers": [42]},
            "wider fan-in": {"fan_in": [4, 6]},
            "narrower fan-in": {"fan_in": [2, 2]},
            "fan-in that rules out differences": {"fan_in": [3, 3]},
            "no noise at all": {"noisy_percent": 0},
            "noise on every record": {"noisy_percent": 100},
            "no faults at all": {"fault_percent": [0, 0]},
            "two faults in every law": {"fault_percent": [100, 100]},
            "no open law": {"open_percent": [0, 0]},
            "only open laws": {"open_percent": [100, 100]},
        }
        for name, settings in cases.items():
            with self.subTest(name):
                self.refused(self.changed(**settings))

    def test_the_evaluator_process_refuses_them(self):
        for settings in ({"records": [30, 60]}, {"layers": [42]}, {"noisy_percent": 0}):
            with self.subTest(settings):
                self.assertEqual(self.evaluate(self.write(self.changed(**settings))).returncode, 2)

    def test_settings_that_fit_the_packet_but_were_not_used(self):
        """Nothing in the packet contradicts these. Only rebuilding the world from its seed can."""
        for settings in ({"records": [3, 60]}, {"inputs": [2, 10]}, {"noisy_percent": 51}, {"open_percent": [19, 80]},
                         {"fan_in": [2, 4]}):  # fmt: skip
            with self.subTest(settings):
                self.assertNotEqual(dumps(generate("dev:1", make_config(**settings))[0]), self.raw)
                with self.assertRaises(IntegrityError):
                    scoring.score_all(self.raw, dumps(self.changed(**settings)), silent(self.packet))

    def test_seed_canary_and_search_record_belong_to_the_world(self):
        digit = "0" if self.truth["canary"][0] != "0" else "1"
        edits = {
            "another seed": lambda t: t.update(seed="dev:2"),
            "a private seed": lambda t: t.update(seed=SYNTHETIC),
            "another canary": lambda t: t.update(canary=digit + t["canary"][1:]),
            "another search record": lambda t: t["hidden_laws"]["L01"].update(designs=t["hidden_laws"]["L01"]["designs"] + 1),
            "a search longer than the generator allows": lambda t: t["hidden_laws"]["L01"].update(designs=MAX_DESIGNS + 1),
        }
        for name, edit in edits.items():
            truth = copy.deepcopy(self.truth)
            edit(truth)
            with self.subTest(name), self.assertRaises(IntegrityError):
                scoring.score_all(self.raw, dumps(truth), silent(self.packet))

    def test_rebuilding_stops_where_the_recorded_search_stopped(self):
        """Wrong settings must not be able to send the evaluator on a search of its own."""
        designs = {law: hidden["designs"] for law, hidden in self.truth["hidden_laws"].items()}
        self.assertGreater(max(designs.values()), 100)
        again = generate("dev:1", make_config(), stop_after=designs)
        self.assertEqual((dumps(again[0]), dumps(again[1])), (self.raw, dumps(self.truth)))
        with self.assertRaises(RuntimeError):
            generate("dev:1", make_config(), stop_after={**designs, max(designs, key=designs.get): 3})

    def test_the_evaluator_process_rebuilds_the_world(self):
        folder = self.write(self.changed(noisy_percent=51))
        self.assertEqual(self.evaluate(folder).returncode, 2)
        self.assertFalse((folder / "report").exists())


class S1Commitment(Files):
    """Confirmatory mode is exercised on the published synthetic seed only."""

    seed = SYNTHETIC

    def confirm(self, *extra, truth=None):
        folder = self.write(truth)
        return self.evaluate(folder, "--mode", "confirmatory", *extra), folder

    def test_scores_name_their_mode(self):
        folder = self.write()
        self.assertEqual(self.evaluate(folder).returncode, 0)
        self.assertEqual(json.loads((folder / "report/scores.json").read_bytes())["mode"], "development")

    def test_confirmatory_mode_needs_a_hash_kept_elsewhere(self):
        done, folder = self.confirm("--commitment-ref", "test fixture")
        self.assertEqual(done.returncode, 2)
        self.assertIn("hash", done.stderr)
        self.assertNotIn("unrecognized", done.stderr)
        self.assertFalse((folder / "report").exists())

    def test_confirmatory_mode_needs_a_note_of_where_it_was_kept(self):
        done, _ = self.confirm("--truth-sha256", sha256(dumps(self.truth)))
        self.assertEqual(done.returncode, 2)
        self.assertIn("kept", done.stderr)

    def test_confirmatory_mode_refuses_another_truth_file(self):
        done, _ = self.confirm("--truth-sha256", "0" * 64, "--commitment-ref", "test fixture")
        self.assertEqual(done.returncode, 2)
        self.assertIn("committed", done.stderr)

    def test_confirmatory_mode_runs_and_says_so_when_both_are_given(self):
        done, folder = self.confirm("--truth-sha256", sha256(dumps(self.truth)), "--commitment-ref", "test fixture")
        self.assertEqual(done.returncode, 0, done.stderr)
        scores = json.loads((folder / "report/scores.json").read_bytes())
        self.assertEqual((scores["mode"], scores["truth_commitment"]), ("confirmatory", "matched"))
        self.assertEqual(scores["commitment_ref"], "test fixture")
        self.assertNotIn("SOFTWARE VERIFICATION ONLY", done.stdout)


class S1PublicSeeds(Files):
    def test_confirmatory_mode_refuses_public_development_seeds(self):
        folder = self.write()
        done = self.evaluate(folder, "--mode", "confirmatory", "--truth-sha256", sha256(dumps(self.truth)),
                             "--commitment-ref", "test fixture")  # fmt: skip
        self.assertEqual(done.returncode, 2)
        self.assertIn("development seed", done.stderr)


WRONG_LISTS = [None, True, 0, "affine", {}, [], [[]], [{}], [None, None], [True, True], ["affine", ["affine"]],
               [[1], [2]], [-1, 5], {"affine": 1}]  # fmt: skip
WRONG_NUMBERS = [None, True, "50", [], [50], {}, -1, 10**30]
WRONG_ANYWHERE = [None, True, 0, "", "x", [], {}, [[]], [{}]]


class S2ErrorHandling(Files):
    def test_invalid_family_types_do_not_crash_the_evaluator(self):
        for families in ([["affine"]], [{"affine": 1}], [[]], ["affine", ["gated"]]):
            with self.subTest(families=families):
                done = self.evaluate(self.write(self.changed(families=families)))
                self.assertEqual(done.returncode, 2)
                self.assertIn("integrity check failed", done.stderr)

    def test_every_setting_survives_malformed_values(self):
        for key, value in self.truth["config"].items():
            for wrong in WRONG_LISTS if isinstance(value, list) else WRONG_NUMBERS:
                with self.subTest(key=key, wrong=wrong):
                    self.refused(self.changed(**{key: wrong}))

    def test_unreadable_inputs_are_refused_not_crashed(self):
        folder = self.write()
        (folder / "taken").mkdir()
        cases = {
            "truth file missing": {"truth": folder / "absent.json"},
            "packet file missing": {"packet": folder / "absent.json"},
            "truth is a directory": {"truth": folder / "answers"},
            "report directory exists": {"report-dir": folder / "taken"},
        }
        for name, paths in cases.items():
            with self.subTest(name):
                done = self.evaluate(folder, **paths)
                self.assertEqual(done.returncode, 2)
                self.assertFalse((folder / "report").exists())


class S2FailClosed(Files):
    """Should a check ever break in a way nobody foresaw, that must be a refusal as well."""

    def test_an_internal_error_in_the_checks_is_a_refusal(self):
        with mock.patch("genesis.private.truth.analyse", side_effect=KeyError("planted")):
            with self.assertRaisesRegex(IntegrityError, "unexpected KeyError"):
                scoring.check_truth(self.raw, dumps(self.truth))

    def test_an_internal_error_in_the_evaluator_is_exit_code_2(self):
        """Not the traceback's exit code 1, which also means 'some answer was invalid'."""
        folder = self.write()
        argv = ["--packet", str(folder / "packet.json"), "--truth", str(folder / "truth.json"),
                "--answers-dir", str(folder / "answers"), "--report-dir", str(folder / "report")]  # fmt: skip
        stderr = io.StringIO()
        with mock.patch("genesis.evaluator.__main__.score_all", side_effect=ZeroDivisionError("planted")):
            with contextlib.redirect_stderr(stderr):
                code = evaluator_main(argv)
        self.assertEqual(code, 2)
        self.assertIn("integrity check failed: unexpected ZeroDivisionError", stderr.getvalue())
        self.assertFalse((folder / "report").exists())


def paths_into(obj, prefix=()):
    """Every position in a JSON document, as a tuple of keys and indexes."""
    yield prefix
    items = obj.items() if isinstance(obj, dict) else enumerate(obj) if isinstance(obj, list) else ()
    for key, value in items:
        yield from paths_into(value, prefix + (key,))


def replaced(obj, path, value):
    out = copy.deepcopy(obj)
    target = out
    for key in path[:-1]:
        target = target[key]
    target[path[-1]] = value
    return out


class S2Robustness(Files):
    """Put a wrong value at every position of the truth file and the packet, one at a time.

    Each changed pair of files must be refused, and refused in the controlled way. The
    full check is used, so a change that leaves the files consistent with each other is
    still caught when the world is rebuilt from its seed.
    """

    def swept(self, document, check, keep):
        tried = 0
        for path in paths_into(document):
            if not path or not keep(path):
                continue
            for wrong in WRONG_ANYWHERE:
                changed = replaced(document, path, wrong)
                if dumps(changed) == dumps(document):
                    continue  # the value was already there
                tried += 1
                try:
                    check(changed)
                except IntegrityError as exc:
                    self.assertNotIn("unexpected", str(exc), f"{path} = {wrong!r} has no check of its own")
                    continue
                except Exception as exc:  # the defect: anything but a controlled refusal
                    self.fail(f"{path} = {wrong!r} raised {type(exc).__name__}: {exc}")
                self.fail(f"{path} = {wrong!r} was accepted")
        return tried

    def test_truth_file(self):
        # One law, one record and one claim stand for the rest: the checks treat them alike.
        def keep(path):
            if path[0] == "hidden_laws":
                return path[1:2] in ((), ("L01",))
            if path[0] == "hidden_records":
                return path[1:2] in ((), ("R001",))
            if path[0] == "reference":
                return len(path) < 3 or path[2] in ("L01", "R001", self.packet["queries"][0])
            return True

        tried = self.swept(self.truth, lambda truth: scoring.score_all(self.raw, dumps(truth), {}), keep)
        self.assertGreater(tried, 400)

    def test_packet(self):
        def keep(path):
            if path[0] == "task":
                return len(path) < 4
            return path[0] == "limits" or len(path) < 2 or path[1] == 0

        def check(packet):
            raw = dumps(packet)
            scoring.score_all(raw, dumps({**self.truth, "packet_sha256": sha256(raw)}), {})

        self.assertGreater(self.swept(self.packet, check, keep), 400)


class S3Records(Files):
    def run_of(self, profile):
        """What characterize.run_one hands on for one world, built here without the sandbox."""
        packet, truth = world("dev:1", profile)
        answers = honest_answers(packet)
        scores = scoring.score_all(dumps(packet), dumps(truth), {n: (a, b"", "ok") for n, a in answers.items()},
                                   sha256(dumps(truth)))  # fmt: skip
        runtime = {"python": "3.12.3", "platform": "test", "run": manifest(dumps(packet), answers)}
        return {"profile": profile, "seed": 1, "scores": scores, "runtime": runtime}

    def setUp(self):
        super().setUp()
        self.runs = [self.run_of("nothing"), self.run_of("inference-2")]
        self.out = self.base / "out"
        characterize.write_reports(self.runs, self.out)

    def test_every_world_and_system_is_kept(self):
        lines = (self.out / "records.jsonl").read_bytes().splitlines(keepends=True)
        self.assertEqual(len(lines), len(self.runs))
        for line, run in zip(lines, self.runs):
            got = json.loads(line)
            self.assertEqual(dumps(got), line, "one canonical JSON document per line")
            packet, truth = world("dev:1", run["profile"])
            self.assertEqual((got["profile"], got["seed"]), (run["profile"], 1))
            self.assertEqual(got["scores"], run["scores"], "every metric of every system, not a summary")
            self.assertEqual(set(got["scores"]["systems"]), set(SOLVERS))
            self.assertEqual(got["scores"]["packet_sha256"], sha256(dumps(packet)))
            self.assertEqual(got["scores"]["truth_sha256"], sha256(dumps(truth)))
            self.assertEqual(got["scores"]["allowances"], packet["limits"])
            self.assertEqual(got["scores"]["config"]["profile"], run["profile"])
            self.assertEqual(got["scores"]["config"]["settings"], truth["config"])
            self.assertEqual(got["scores"]["config"]["sha256"], sha256(dumps(truth["config"])))
            self.assertEqual(got["run"]["limits"], LIMITS)
            self.assertEqual(got["run"]["staged_code_sha256"], manifest_header(b"")["staged_code_sha256"])
            for name, answer in honest_answers(packet).items():
                entry = got["run"]["systems"][name]
                self.assertEqual(set(entry), {"outcome", "exit", "answer_sha256", "stderr_sha256", "stdin_sha256"})
                self.assertEqual((entry["outcome"], entry["answer_sha256"]), ("ok", sha256(answer)))
                system = got["scores"]["systems"][name]
                self.assertIn(system["execution"]["status"], ("answered", "abstained"))
                self.assertEqual(system["work_self_reported"], json.loads(answer)["work"])

    def test_measurements_are_kept_apart_from_what_is_reproducible(self):
        lines = (self.out / "measurements.jsonl").read_bytes().splitlines()
        self.assertEqual(len(lines), len(self.runs))
        for line, run in zip(lines, self.runs):
            got = json.loads(line)
            self.assertEqual((got["profile"], got["seed"], got["python"]), (run["profile"], 1, "3.12.3"))
            for name in SOLVERS:
                self.assertEqual(got["systems"][name], {"wall_ms": 100, "cpu_ms": 90, "max_rss_kib": 15000})
        self.assertNotIn(b"cpu_ms", (self.out / "records.jsonl").read_bytes())

    def test_aggregates_can_be_rebuilt_from_the_records_alone(self):
        again = self.base / "again"
        characterize.rebuild(self.out / "records.jsonl", again)
        for name in ("results.json", "tables.md"):
            self.assertEqual((again / name).read_bytes(), (self.out / name).read_bytes(), name)
        results = json.loads((self.out / "results.json").read_bytes())
        self.assertEqual(results["records_sha256"], sha256((self.out / "records.jsonl").read_bytes()))
        # The same totals, added up here from the individual records and nothing else.
        records = [json.loads(line) for line in (self.out / "records.jsonl").read_bytes().splitlines()]
        for run in records:
            for name in SOLVERS:
                mine = run["scores"]["systems"][name]
                pooled = results["results"][run["profile"]]["systems"][name]
                self.assertEqual(pooled["rules"]["num"], mine["rule_recovery"]["accuracy"]["num"])
                self.assertEqual(pooled["exact tracing"]["num"], mine["traceability"]["exact"]["num"])
                self.assertEqual(pooled["work"]["inference"]["used"], mine["work_self_reported"]["inference"])
                self.assertEqual(pooled["work"]["inference"]["allowed"], run["scores"]["allowances"]["inference"])

    def test_aggregates_that_do_not_follow_from_the_records_are_noticed(self):
        characterize.verify(self.out)
        path = self.out / "records.jsonl"
        path.write_bytes(path.read_bytes().replace(b'"unresolved"', b'"correct"', 1))
        with self.assertRaises(ValueError):
            characterize.verify(self.out)


class S4ConventionalBaseline(unittest.TestCase):
    def test_a_conflict_prioritised_table_is_registered(self):
        """Registered means the runner gives it the same packet bytes, sandbox and limits."""
        self.assertIn("table_conflict", SOLVERS)
        self.assertIn("table_conflict", REGISTERED)
        self.assertEqual(set(REGISTERED), set(SOLVERS))
        self.assertEqual(set(REGISTERED) - {"table_conflict"}, set(ORIGINAL_SIX))

    def test_with_the_full_allowance_it_differs_from_the_table_only_in_work_reported(self):
        """Same search, same tracing. It pays one traversal unit per pair of replicates it compares."""
        for n in (1, 2, 3):
            packet = world(f"dev:{n}")[0]
            plain, prioritised = SOLVERS["table"](packet), SOLVERS["table_conflict"](packet)
            groups = {}
            for r in packet["records"]:
                key = (r["law"], tuple(r["inputs"]))
                groups[key] = groups.get(key, 0) + 1
            pairs = sum(k * (k - 1) // 2 for k in groups.values())
            self.assertGreater(pairs, 0)
            self.assertEqual({**prioritised, "work": None}, {**plain, "work": None})
            self.assertEqual(prioritised["work"]["inference"], plain["work"]["inference"])
            self.assertEqual(prioritised["work"]["traversal"], plain["work"]["traversal"] + pairs)

    def test_it_never_traces_less_than_the_table(self):
        """Tracing comes first, so comparing replicates can only use what tracing left over."""
        for profile in ("traversal-2", "traversal-10", "nothing"):
            packet = world("dev:1", profile)[0]
            plain, prioritised = SOLVERS["table"](packet), SOLVERS["table_conflict"](packet)
            self.assertEqual(prioritised["claims"], plain["claims"], profile)
            self.assertLessEqual(prioritised["work"]["traversal"], packet["limits"]["traversal"])

    def test_it_searches_the_law_whose_rows_clash_first(self):
        """L01 is y = 2x + 1, read cleanly. L02 is y = 3x + 2 with a second, false reading at x = 3.

        With one unit less than both laws need, the plain table finishes L01 and misses
        the contradiction. Searching L02 first finds it.
        """
        rows = [record(x + 1, "L01", [x], 2 * x + 1) for x in range(10)]
        rows += [record(x + 11, "L02", [x], 3 * x + 2) for x in range(10)]
        rows.append(record(21, "L02", [3], 30))
        full = make_packet({"L01": 1, "L02": 1}, rows, [claim(1, "reading", ["R021"], 30)])
        needed = SOLVERS["table"](full)["work"]["inference"]
        tight = {**full, "limits": {**full["limits"], "inference": needed - 1}}
        plain, prioritised = SOLVERS["table"](tight), SOLVERS["table_conflict"](tight)
        self.assertEqual([plain["laws"][law]["status"] for law in ("L01", "L02")], ["determined", "unresolved"])
        self.assertEqual([prioritised["laws"][law]["status"] for law in ("L01", "L02")], ["unresolved", "determined"])
        self.assertEqual((plain["records"]["R021"], prioritised["records"]["R021"]), ("unresolved", "contradictory"))
        self.assertEqual(prioritised["laws"]["L02"]["rule"], {"family": "affine", "params": [3, 2]})


if __name__ == "__main__":
    unittest.main()
