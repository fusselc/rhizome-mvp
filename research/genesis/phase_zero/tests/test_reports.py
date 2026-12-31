"""The two reporting tools: do they measure what they say?"""

import copy
import json
import tempfile
import unittest
from pathlib import Path

from genesis import characterize, controls
from genesis.contract.codec import dumps, sha256
from genesis.contract.packet import SYSTEMS
from genesis.evaluator.score import score_all
from genesis.private.config import PROFILES
from genesis.runner.staging import LIMITS, manifest_header
from reports import work_accounting_probe as probe

from .support import ROOT, dev_world, isolation_expected
from .test_second_audit_regressions import honest_answers, manifest, world

COMMITTED = ROOT / "reports" / "second-audit"


class Controls(unittest.TestCase):
    def test_auc_by_hand(self):
        self.assertEqual(controls.auc([1, 2, 3, 4], [0, 0, 1, 1]), 1.0)
        self.assertEqual(controls.auc([4, 3, 2, 1], [0, 0, 1, 1]), 0.0)
        self.assertEqual(controls.auc([5, 5, 5, 5], [0, 1, 0, 1]), 0.5)
        self.assertEqual(controls.auc([1, 2, 3], [0, 1, 0]), 0.5)  # beats one negative, loses to one
        self.assertIsNone(controls.auc([1, 2], [1, 1]))

    def test_a_planted_shortcut_is_found_and_noise_is_not(self):
        """Positive and negative control for the learned predictor itself."""

        def world(n, informative):
            laws = []
            for i in range(8):
                label = controls.DRBG(f"dev:{n}|{i}|label").below(2) == 1
                noise = controls.DRBG(f"dev:{n}|{i}|noise").below(100)
                laws.append({"label": label, "metadata": {"a": noise + 200 * label * informative, "b": i}})
            return {"laws": laws}

        for informative, low, high in ((1, 0.99, 1.0), (0, 0.35, 0.65)):
            train, test = [world(n, informative) for n in range(40)], [world(n, informative) for n in range(40, 80)]
            self.assertTrue(low <= controls.learned(train, test, ["metadata"])["auc"] <= high)

    def test_metadata_features_never_read_a_value(self):
        packet, _ = dev_world(1)
        altered = copy.deepcopy(packet)
        for r in altered["records"]:
            r["value"] = 7
        reach = {"claims": {}, "readings": {}}
        for law in packet["laws"]:
            before, after = (controls._law_features(p, law, 0, reach)[0] for p in (packet, altered))
            self.assertEqual(before, after)


class Records(unittest.TestCase):
    """What the totals refuse to be added up from. The runs are made here, without the sandbox."""

    @classmethod
    def setUpClass(cls):
        cls.runs, cls.lines = [], []
        for profile in ("nothing", "inference-2"):
            packet, truth = world("dev:1", profile)
            answers = honest_answers(packet)
            given = {name: (answer, b"", "ok") for name, answer in answers.items()}
            scores = score_all(dumps(packet), dumps(truth), given, sha256(dumps(truth)))
            runtime = {"python": "3.12.3", "platform": "test", "run": manifest(dumps(packet), answers)}
            run = {"profile": profile, "seed": 1, "scores": scores, "runtime": runtime}
            cls.runs.append(run)
            cls.lines.append(dumps(characterize.split(run)[0]))

    def changed(self, edit):
        record = json.loads(self.lines[0])
        edit(record)
        return dumps(record) + self.lines[1]

    def test_honest_records_add_up(self):
        document = json.loads(characterize.aggregate(b"".join(self.lines))[0])
        self.assertEqual((document["worlds"], document["modes"]), (2, ["development"]))
        self.assertEqual(list(document["results"]), ["nothing", "inference-2"])
        self.assertEqual(document["profiles"]["inference-2"]["seeds"], [1])
        self.assertEqual(document["records_sha256"], sha256(b"".join(self.lines)))

    def test_records_that_must_not_be_added_up(self):
        cases = {
            "a world counted twice": (b"".join(self.lines) + self.lines[0], "twice"),
            "a line that is not canonical": (self.lines[0].replace(b'{"profile"', b'{ "profile"', 1), "canonical"),
            "a line cut short": (self.lines[0][:-20], "not a record"),
            "no records at all": (b"", "no records"),
            "another profile's name": (self.changed(lambda r: r.update(profile="baseline")), "filed under"),
            "a profile that does not exist": (self.changed(lambda r: r.update(profile="easy")), "filed under"),
            "a seed that is not a number": (self.changed(lambda r: r.update(seed=[1])), "not a record"),
            "no scores": (self.changed(lambda r: r.pop("scores")), "not a record"),
            "a system left out": (self.changed(lambda r: r["scores"]["systems"].pop("table")), "expected shape"),
            "no allowances": (self.changed(lambda r: r["scores"].pop("allowances")), "expected shape"),
            "no record of the run": (self.changed(lambda r: r.pop("run")), "expected shape"),
        }
        for name, (content, why) in cases.items():
            with self.subTest(name), self.assertRaisesRegex(ValueError, why):
                characterize.aggregate(content)

    def test_files_that_do_not_belong_together_are_refused(self):
        """One file is changed at a time and stays well formed, so only the comparison can notice."""
        cases = {
            "results.json": (lambda content: content.replace(b'"worlds": 2', b'"worlds": 3', 1), "results.json does not follow"),
            "tables.md": (lambda content: content.replace(b"0.000", b"1.000", 1), "tables.md does not follow"),
            "records.jsonl": (lambda content: self.changed(lambda r: r.update(seed=2)), "results.json does not follow"),
            "measurements.jsonl": (lambda content: content.splitlines(keepends=True)[0], "describes other runs"),
        }
        for name, (change, why) in cases.items():
            with self.subTest(name), tempfile.TemporaryDirectory(prefix="genesis-test-") as tmp:
                out = Path(tmp) / "out"
                characterize.write_reports(self.runs, out)
                self.assertEqual(characterize.verify(out), 2)
                before = (out / name).read_bytes()
                (out / name).write_bytes(change(before))
                self.assertNotEqual((out / name).read_bytes(), before, "the change did nothing")
                with self.assertRaisesRegex(ValueError, why):
                    characterize.verify(out)


@unittest.skipUnless(isolation_expected(), "needs Linux; required in CI")
class Characterization(unittest.TestCase):
    def test_every_system_is_reported_and_ties_are_counted(self):
        runs = [characterize.run_one(("nothing", 1)), characterize.run_one(("baseline", 1))]
        for run, solved in zip(runs, (0, 8)):
            got = characterize.summarise([run])
            self.assertEqual(tuple(got["systems"]), SYSTEMS)
            for s in got["systems"].values():
                self.assertEqual((s["rules"]["num"], s["rules"]["den"]), (solved, 8))
            for row in got["comparisons"].values():
                self.assertEqual(row["rules"], {"win": 0, "tie": 1, "loss": 0, "nothing to measure": 0})
        text = characterize.tables({"nothing": characterize.summarise(runs[:1])})
        self.assertEqual(text.count("| nothing | no allowance |"), len(SYSTEMS))

    def test_a_real_run_is_recorded_whole_and_its_totals_follow_from_the_records(self):
        """The same path as the committed reports: sandboxed runs, then records, then totals."""
        run = characterize.run_one(("inference-2", 2))
        self.assertEqual(set(run), {"profile", "seed", "scores", "runtime"})
        with tempfile.TemporaryDirectory(prefix="genesis-test-") as tmp:
            out = Path(tmp) / "out"
            characterize.write_reports([run], out)
            self.assertEqual(characterize.verify(out), 1)
            record = json.loads((out / "records.jsonl").read_bytes())
            measured = json.loads((out / "measurements.jsonl").read_bytes())
        self.assertEqual(record["scores"], run["scores"])
        self.assertEqual((record["scores"]["mode"], record["scores"]["truth_commitment"]), ("development", "matched"))
        self.assertEqual(record["scores"]["config"]["profile"], "inference-2")
        self.assertEqual(tuple(sorted(record["run"]["systems"])), tuple(sorted(SYSTEMS)))
        for name in SYSTEMS:
            self.assertEqual(record["run"]["systems"][name]["outcome"], "ok")
            self.assertGreater(measured["systems"][name]["max_rss_kib"], 0)


class CommittedReports(unittest.TestCase):
    """The records in reports/second-audit: complete, made by this code, and reproducible here."""

    @classmethod
    def setUpClass(cls):
        cls.records = [json.loads(line) for line in (COMMITTED / "records.jsonl").read_bytes().splitlines()]

    def test_the_totals_follow_from_the_records(self):
        self.assertEqual(characterize.verify(COMMITTED), len(PROFILES) * len(characterize.SEEDS))

    def test_every_world_and_every_system_is_on_record(self):
        worlds = [(record["profile"], record["seed"]) for record in self.records]
        self.assertEqual(worlds, [(profile, seed) for profile in PROFILES for seed in characterize.SEEDS])
        staged = manifest_header(b"")["staged_code_sha256"]
        for record in self.records:
            with self.subTest(profile=record["profile"], seed=record["seed"]):
                scores = record["scores"]
                self.assertEqual(sorted(scores["systems"]), sorted(SYSTEMS))
                self.assertEqual(sorted(record["run"]["systems"]), sorted(SYSTEMS))
                self.assertEqual((scores["mode"], scores["truth_commitment"], scores["truth_regeneration"]), ("development", "matched", "matched"))
                self.assertEqual(record["run"]["limits"], LIMITS)
                self.assertEqual(record["run"]["staged_code_sha256"], staged, "made with other investigators than these")
                for entry in record["run"]["systems"].values():
                    self.assertEqual(entry["stdin_sha256"], scores["packet_sha256"])

    def test_records_are_reproduced_from_their_seeds(self):
        """Three worlds, made again here without the sandbox: same files, same answers, same scores."""
        by_world = {(record["profile"], record["seed"]): record for record in self.records}
        for profile, seed in (("inference-2", 3), ("traversal-5", 8), ("faults-max", 5)):
            with self.subTest(profile=profile, seed=seed):
                record = by_world[profile, seed]
                packet, truth = world(f"dev:{seed}", profile)
                self.assertEqual(sha256(dumps(packet)), record["scores"]["packet_sha256"])
                self.assertEqual(sha256(dumps(truth)), record["scores"]["truth_sha256"])
                answers = honest_answers(packet)
                for name in SYSTEMS:
                    self.assertEqual(sha256(answers[name]), record["run"]["systems"][name]["answer_sha256"], name)
                given = {name: (answer, b"", "ok") for name, answer in answers.items()}
                self.assertEqual(score_all(dumps(packet), dumps(truth), given, sha256(dumps(truth))), record["scores"])

    def test_a_second_run_of_the_same_worlds_measured_other_times(self):
        """measurements-run2.jsonl is from a second full run whose records were the same byte for byte."""
        first, second = ([json.loads(line) for line in (COMMITTED / name).read_bytes().splitlines()] for name in ("measurements.jsonl", "measurements-run2.jsonl"))
        self.assertEqual([(m["profile"], m["seed"]) for m in first], [(record["profile"], record["seed"]) for record in self.records])
        self.assertEqual([(m["profile"], m["seed"]) for m in second], [(record["profile"], record["seed"]) for record in self.records])
        cpu = [(a["systems"][name]["cpu_ms"], b["systems"][name]["cpu_ms"]) for a, b in zip(first, second) for name in SYSTEMS]
        self.assertEqual(len(cpu), len(self.records) * len(SYSTEMS))
        self.assertEqual(sum(a != b for a, b in cpu), 1517, "the documents quote this number")
        self.assertLess(max(max(pair) for pair in cpu), 1000 * LIMITS["cpu_seconds"])


class WorkAccountingProbe(unittest.TestCase):
    """The probe behind WORK-ACCOUNTING-PROPOSAL.md: does it show what the proposal says it shows?"""

    def test_the_counter_follows_the_work_once_it_has_seen_the_code(self):
        probe.instructions(probe._loop, 10)  # the first sight of a function may be missed
        small, again, large = (probe.instructions(probe._loop, n)[0] for n in (10, 10, 1010))
        self.assertEqual(small, again)
        self.assertGreater(small, 0)
        self.assertGreaterEqual(large - small, 3 * 1000)

    def test_what_a_counter_inside_the_interpreter_misses(self):
        for hidden in (probe._builtin, probe._switched_off):
            with self.subTest(hidden.__name__):
                probe.instructions(hidden, 10)
                counted, total = probe.instructions(hidden, 100_000)
                self.assertEqual(total, sum(range(100_000)))
                self.assertLess(counted, 100)

    def test_the_committed_figures_follow_from_the_committed_records(self):
        document = json.loads((COMMITTED / "work-accounting-probe.json").read_bytes())
        self.assertEqual(document["measured"]["sandboxed_cpu"], json.loads(json.dumps(probe.sandboxed_cpu(COMMITTED))))

    def test_under_reported_work_is_still_accepted_as_the_committed_file_says(self):
        """A known limit, not a fix. If this fails, under-reporting is detected and the documents are out of date."""
        committed = json.loads((COMMITTED / "work-accounting-probe.json").read_bytes())["counted"]["under_reporting"]
        self.assertEqual(committed["dev:1"], json.loads(json.dumps(probe.under_reporting(seeds=(1,))["dev:1"])))
        for seed, entry in committed.items():
            for name in SYSTEMS:
                with self.subTest(seed=seed, system=name):
                    cheat = entry["systems"][name]["doing_the_work_and_reporting_none"]
                    self.assertEqual((cheat["valid"], cheat["status"]), (True, "answered"))
                    self.assertEqual(entry["systems"][name]["keeping_to_the_allowance"]["status"], "abstained")

    def test_the_answer_and_the_reported_work_do_not_depend_on_the_string_hash_seed(self):
        """Two new interpreters with different seeds. Their instruction counts may differ and are not compared."""
        name, seed = probe.ONE
        records = map(json.loads, (COMMITTED / "records.jsonl").read_bytes().splitlines())
        record = next(r for r in records if (r["profile"], r["seed"]) == ("baseline", seed))
        for hash_seed in ("0", "1"):
            with self.subTest(hash_seed=hash_seed):
                run = probe.in_a_fresh_process(hash_seed)
                self.assertEqual(run["answer_sha256"], record["run"]["systems"][name]["answer_sha256"])
                self.assertEqual(run["units"], sum(record["scores"]["systems"][name]["work_self_reported"].values()))
                self.assertGreater(run["instructions"], run["units"])

    def test_the_committed_counts_were_taken_under_one_seed_and_other_seeds_gave_other_counts(self):
        """What the proposal says about the string hash seed, read from the files it cites."""
        for name in ("work-accounting-probe.json", "work-accounting-probe-process-2.json", "work-accounting-probe-py314-windows.json"):
            with self.subTest(name):
                counted = json.loads((COMMITTED / name).read_bytes())["counted"]
                self.assertEqual(counted["string_hash_seed"], "0")
                self.assertEqual(counted["unit_cost"]["repeat_counted_differently"], 0)
                seeds = counted["hash_seed"]
                self.assertEqual([run["seed"] for run in seeds["runs"]], list(probe.HASH_SEEDS))
                found = [run["instructions"] for run in seeds["runs"]]
                self.assertEqual(found[0], found[1], "one seed, two counts")
                self.assertEqual(len(set(found)), 3, "three seeds were expected to give three counts")
                self.assertEqual(len({(run["units"], run["answer_sha256"]) for run in seeds["runs"]}), 1)
                self.assertEqual((seeds["same_seed_same_count"], seeds["different_counts"], seeds["same_answer_and_units_in_all"]), (True, 3, True))

    def test_two_processes_agree_on_every_count_under_one_seed_and_disagreed_without_one(self):
        """The second half is a failure on record: the probe of 792400f said two processes agree, and they did not."""
        first, second = (json.loads((COMMITTED / name).read_bytes()) for name in ("work-accounting-probe.json", "work-accounting-probe-process-2.json"))
        self.assertEqual(first["counted"], second["counted"])
        self.assertEqual(first["measured"]["sandboxed_cpu"], second["measured"]["sandboxed_cpu"])
        self.assertNotEqual(first["measured"]["cpu_time"], second["measured"]["cpu_time"])
        old = [json.loads((COMMITTED / "unseeded-probe-792400f" / f"process-{n}.json").read_bytes())["counted"] for n in (1, 2)]
        self.assertNotIn("string_hash_seed", old[0])
        runs = [[run for world in each["unit_cost"]["worlds"].values() for run in world.values()] for each in old]
        self.assertEqual([run["work_reported"] for run in runs[0]], [run["work_reported"] for run in runs[1]])
        apart = [abs(a["instructions"] - b["instructions"]) for a, b in zip(*runs)]
        self.assertEqual((len(apart), sum(gap > 0 for gap in apart), min(apart), max(apart)), (21, 21, 8, 56))
        self.assertEqual(old[0]["under_reporting"], old[1]["under_reporting"])
        self.assertEqual(old[0]["under_reporting"], first["counted"]["under_reporting"])


if __name__ == "__main__":
    unittest.main()
