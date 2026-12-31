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

from .support import dev_world, isolation_expected
from .test_second_audit_regressions import honest_answers, manifest, world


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


if __name__ == "__main__":
    unittest.main()
