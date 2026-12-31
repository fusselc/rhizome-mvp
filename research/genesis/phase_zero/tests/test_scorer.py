"""Scorer checks with hand-counted expectations and deliberately bad answers."""

import copy
import unittest

from genesis.contract.codec import dumps, loads, sha256
from genesis.contract.families import enumerate_family, predict
from genesis.evaluator.manifest import read_run
from genesis.evaluator.score import IntegrityError, check_truth, empty_answer, score, score_all
from genesis.oracle.version_space import version_space

from .support import claim, dev_world, line_world, packet as make_packet, record, silent_world, split_world
from .test_audit_regressions import Workspace
from .test_investigators import as_truth

LINE = {"family": "affine", "params": [2, 1]}


def line_answer():
    """The right answer to line_world, written out by hand."""
    world = line_world()
    return {
        "schema": "genesis.answer/2",
        "laws": {"L01": {"status": "determined", "rule": LINE}},
        "records": {r["id"]: "consistent" for r in world["records"]} | {"R012": "contradictory"},
        "claims": {
            "C004": {"status": "sound", "sources": {"R001": ["C004", "C001", "R001"], "R011": ["C004", "C002", "R011"]}},
            "C005": {
                "status": "tainted",
                "sources": {
                    "R001": ["C005", "C004", "C001", "R001"],
                    "R011": ["C005", "C004", "C002", "R011"],
                    "R012": ["C005", "C003", "R012"],
                },
            },
        },
        "work": {"inference": 0, "traversal": 0},
    }


def grade(answer, world=None, truth=None):
    world = world or line_world()
    return score(world, truth or as_truth(world), answer if isinstance(answer, bytes) else dumps(answer))


def value(result, section, key):
    return result[section][key]["value"]


class RuleRecovery(unittest.TestCase):
    def verdict(self, entry, world=None):
        world = world or line_world()
        answer = empty_answer(world)
        answer["laws"]["L01"] = entry
        result = grade(answer, world)
        self.assertTrue(result["valid"], result["problem"])
        return result["rule_recovery"]["verdicts"]["L01"]

    def test_equivalent_rules_score_the_same(self):
        for rule in (LINE, {"family": "quadratic", "params": [0, 2, 1]}):
            self.assertEqual(self.verdict({"status": "determined", "rule": rule}), "correct")

    def test_near_miss_is_wrong(self):
        for rule in ({"family": "affine", "params": [2, 2]}, {"family": "quadratic", "params": [1, 2, 1]}):
            self.assertEqual(self.verdict({"status": "determined", "rule": rule}), "wrong_rule")

    def test_unwarranted_doubt_is_not_rewarded(self):
        entry = {"status": "underdetermined", "witnesses": [LINE, {"family": "affine", "params": [2, 2]}]}
        self.assertEqual(self.verdict(entry), "overcautious")

    def test_open_law_needs_two_real_witnesses(self):
        five = {"family": "affine", "params": [0, 5]}
        step = {"family": "threshold", "params": [1, 5, -9]}
        cases = [
            ([five, step], "correct"),
            ([step, five], "correct"),
            ([{"family": "modular", "params": [6, 1, 5]}, five], "correct"),
            ([five, five], "bad_witnesses"),
            ([five, {"family": "quadratic", "params": [0, 0, 5]}], "bad_witnesses"),  # same rule, other name
            ([five, {"family": "affine", "params": [0, 6]}], "bad_witnesses"),  # not admissible
        ]
        for witnesses, expected in cases:
            with self.subTest(witnesses=witnesses):
                entry = {"status": "underdetermined", "witnesses": witnesses}
                self.assertEqual(self.verdict(entry, silent_world()), expected)

    def test_confident_guess_on_open_law_is_an_overclaim(self):
        """Even the generator's true hidden rule earns nothing if the evidence cannot show it."""
        packet, truth = dev_world(1)
        answer = empty_answer(packet)
        for law_id, hidden in truth["hidden_laws"].items():
            answer["laws"][law_id] = {"status": "determined", "rule": hidden["rule"]}
        result = score(packet, truth, dumps(answer))["rule_recovery"]
        statuses = [law["status"] for law in truth["reference"]["laws"].values()]
        closed, still_open = statuses.count("determined"), statuses.count("underdetermined")
        self.assertTrue(closed and still_open)
        self.assertEqual(result["determined_recovered"], {"num": closed, "den": closed, "value": 1.0})
        self.assertEqual(result["underdetermined_shown"], {"num": 0, "den": still_open, "value": 0.0})
        self.assertEqual(sorted(result["verdicts"].values()), ["correct"] * closed + ["overclaimed"] * still_open)


class ConflictDetection(unittest.TestCase):
    def test_hand_counted_confusion(self):
        answer = line_answer()
        answer["records"]["R001"] = "contradictory"
        answer["records"]["R002"] = "unresolved"
        got = grade(answer)["conflict_detection"]
        self.assertEqual(got["precision"], {"num": 1, "den": 2, "value": 0.5})
        self.assertEqual(got["recall"], {"num": 1, "den": 1, "value": 1.0})
        self.assertEqual(got["f1"], {"num": 2, "den": 3, "value": 0.666667})
        self.assertEqual(got["label_accuracy"], {"num": 10, "den": 12, "value": 0.833333})
        self.assertEqual(got["unresolved"], 1)

    def test_flagging_everything_is_punished(self):
        answer = line_answer()
        answer["records"] = dict.fromkeys(answer["records"], "contradictory")
        world = line_world()
        truth = as_truth(world)
        truth["hidden_records"]["R011"] = {"injected": False, "offset": 1}
        got = grade(answer, world, truth)["conflict_detection"]
        self.assertEqual(got["precision"]["value"], round(1 / 12, 6))
        self.assertEqual(got["noise_called_contradiction"], {"num": 1, "den": 1, "value": 1.0})

    def test_nothing_to_measure_is_null_not_perfect(self):
        world = silent_world()
        got = grade(empty_answer(world), world)
        for key in ("precision", "recall", "f1", "undetermined_recognised"):
            self.assertIsNone(got["conflict_detection"][key]["value"], key)
        self.assertIsNone(got["traceability"]["exact"]["value"])

    def test_undetermined_is_neither_hit_nor_false_alarm(self):
        world = split_world()
        answer = empty_answer(world)
        answer["records"] = dict.fromkeys(answer["records"], "undetermined")
        got = grade(answer, world)["conflict_detection"]
        self.assertIsNone(got["f1"]["value"])
        self.assertEqual(got["undetermined_recognised"]["value"], 1.0)


class Traceability(unittest.TestCase):
    def test_right_answer_is_perfect(self):
        got = grade(line_answer())
        for section, keys in {
            "traceability": ("exact", "source_precision", "source_recall", "valid_chains", "claim_status_accuracy"),
            "conflict_detection": ("precision", "recall", "f1", "label_accuracy"),
            "rule_recovery": ("accuracy",),
        }.items():
            for key in keys:
                self.assertEqual(value(got, section, key), 1.0, key)

    def test_missing_extra_and_broken_chains(self):
        cases = {
            "missing source": (lambda s: s.pop("R001"), "source_recall", (4, 5)),
            "extra source": (lambda s: s.update(R002=["C004", "C001", "R002"]), "source_precision", (5, 6)),
            "chain skips a hop": (lambda s: s.update(R001=["C004", "R001"]), "valid_chains", (4, 5)),
            "chain through a mention": (lambda s: s.update(R001=["C004", "C003", "R001"]), "valid_chains", (4, 5)),
            "chain starts elsewhere": (lambda s: s.update(R001=["C001", "R001"]), "valid_chains", (4, 5)),
            "empty chain": (lambda s: s.update(R001=[]), "valid_chains", (4, 5)),
        }
        for name, (damage, metric, (num, den)) in cases.items():
            with self.subTest(name):
                answer = line_answer()
                damage(answer["claims"]["C004"]["sources"])
                got = grade(answer)["traceability"]
                self.assertEqual((got[metric]["num"], got[metric]["den"]), (num, den))
                self.assertEqual(got["exact"], {"num": 1, "den": 2, "value": 0.5})


class BadOutput(unittest.TestCase):
    def test_malformed_output_scores_as_silence(self):
        world = line_world()
        silence = grade(empty_answer(world))
        for raw in (b"", b"not json", b"[]", b'{"schema":"genesis.answer/2"}', dumps(line_answer())[:-20], b"\x00" * 50):
            with self.subTest(raw=raw[:12]):
                got = grade(raw)
                self.assertFalse(got["valid"])
                for section in ("conflict_detection", "traceability", "rule_recovery"):
                    self.assertEqual(got[section], silence[section])

    def test_silence_earns_nothing(self):
        got = grade(empty_answer(line_world()))
        self.assertEqual(value(got, "rule_recovery", "accuracy"), 0.0)
        self.assertEqual(value(got, "conflict_detection", "f1"), 0.0)
        self.assertEqual(value(got, "traceability", "exact"), 0.0)

    def test_invalid_execution_is_not_abstention(self):
        """Same marks, different status: silence is allowed, breaking the rules is not."""
        world = line_world()
        over = line_answer()
        over["work"]["traversal"] = world["limits"]["traversal"] + 1
        at_limit = line_answer()
        at_limit["work"] = dict(world["limits"])
        cases = {
            "answered": (line_answer(), b"", "ok", None),
            "answered at the limit": (at_limit, b"", "ok", None),
            "abstained": (empty_answer(world), b"", "ok", None),
            "invalid, over budget": (over, b"", "ok", "over_budget"),
            "invalid, malformed": (b"{", b"", "ok", "malformed"),
            "invalid, leak": (line_answer(), b"canary-not-present", "ok", "leak"),
            "invalid, crashed": (line_answer(), b"", "crashed", "crashed"),
        }
        for name, (answer, stderr, outcome, reason) in cases.items():
            with self.subTest(name):
                raw = answer if isinstance(answer, bytes) else dumps(answer)
                got = score(world, as_truth(world), raw, stderr, outcome)
                status = name.split(",")[0].split(" ")[0]
                self.assertEqual(got["execution"], {"status": status, "reason": reason})
                self.assertEqual(got["valid"], status != "invalid")
                self.assertEqual(value(got, "traceability", "exact"), 1.0 if status == "answered" else 0.0)
        self.assertEqual(score(world, as_truth(world), dumps(over))["work_self_reported"], over["work"])

    def test_canary_in_output_or_stderr_voids_the_answer(self):
        packet, truth = dev_world(1)
        good = dumps(empty_answer(packet))
        for stdout, stderr in ((truth["canary"].encode(), b""), (good, truth["canary"].encode()), (good, truth["seed"].encode())):
            got = score(packet, truth, stdout, stderr)
            self.assertFalse(got["valid"])
            self.assertIn("LEAK", got["problem"])
        self.assertTrue(score(packet, truth, good)["valid"])


class ChainDiagnostic(unittest.TestCase):
    def test_worked_by_hand(self):
        """C006 reaches R001 through C004, which also rests on the false R012, or through C005."""
        world = line_world()
        claims = [
            claim(1, "reading", ["R001"], 1),
            claim(2, "reading", ["R012"], 20),
            claim(3, "reading", ["R002"], 3),
            claim(4, "sum", ["C001", "C002"], 21),
            claim(5, "sum", ["C001", "C003"], 4),
            claim(6, "sum", ["C004", "C005"], 25),
        ]
        world = make_packet({"L01": 1}, world["records"], claims, ["C006"])
        answer = empty_answer(world)
        for middle, clean in (("C005", 1), ("C004", 0)):
            answer["claims"]["C006"]["sources"] = {"R001": ["C006", middle, "C001", "R001"]}
            got = grade(answer, world)["chain_diagnostic"]
            self.assertEqual(got["pairs_with_a_choice"], 1)
            self.assertEqual(got["any_path"], 0.5)
            self.assertEqual((got["clean_chains"]["num"], got["clean_chains"]["den"]), (clean, 1))
            self.assertEqual(got["hops"]["num"], 3)
        self.assertEqual(grade(answer, world)["traceability"]["valid_chains"]["den"], 1)
        self.assertEqual(grade(answer, world)["traceability"]["valid_chains"]["num"], 1, "either path is a valid chain")


class TruthIntegrity(unittest.TestCase):
    """Every way of damaging the truth file that the audit named, and then some."""

    @classmethod
    def setUpClass(cls):
        cls.packet, cls.truth = dev_world(1)
        cls.raw = dumps(cls.packet)
        hidden = cls.truth["hidden_records"]
        cls.honest = next(r["id"] for r in cls.packet["records"] if not hidden[r["id"]]["injected"])
        cls.fault = next(rid for rid, h in hidden.items() if h["injected"])

    def refused(self, edit, raw=None):
        bad = copy.deepcopy(self.truth)
        edit(bad)
        with self.assertRaises(IntegrityError) as caught:
            check_truth(raw or self.raw, dumps(bad))
        # Damage that was foreseen is refused by its own check, not by the net beneath them all.
        self.assertNotRegex(str(caught.exception), r"^unexpected \w+:")

    def test_original_passes(self):
        check_truth(self.raw, dumps(self.truth))
        check_truth(self.raw, dumps(self.truth), sha256(dumps(self.truth)))

    def test_damage_is_refused(self):
        honest, fault = self.honest, self.fault
        edits = {
            "other packet": lambda t: t.update(packet_sha256="0" * 64),
            "missing section": lambda t: t.pop("config"),
            "old schema": lambda t: t.update(schema="genesis.truth/1"),
            "malformed seed": lambda t: t.update(seed="1"),
            "malformed canary": lambda t: t.update(canary=""),
            "hidden law for no public law": lambda t: t["hidden_laws"].update(L99=t["hidden_laws"]["L01"]),
            "hidden record for no public record": lambda t: t["hidden_records"].update(R999={"injected": False, "offset": 0}),
            "extra field in a law": lambda t: t["hidden_laws"]["L01"].update(note=1),
            "rule out of bounds": lambda t: t["hidden_laws"]["L01"]["rule"].update(params=[99, 99, 99]),
            "unknown family": lambda t: t["hidden_laws"]["L01"]["rule"].update(family="cubic"),
            "family is a list": lambda t: t["hidden_laws"]["L01"]["rule"].update(family=[]),
            "another valid rule": lambda t: t["hidden_laws"].update(L01=t["hidden_laws"]["L02"], L02=t["hidden_laws"]["L01"]),
            "fault count": lambda t: t["hidden_laws"]["L01"].update(faults=(t["hidden_laws"]["L01"]["faults"] + 1) % 3),
            "fault count out of range": lambda t: t["hidden_laws"]["L01"].update(faults=3),
            "honest record called a fault": lambda t: t["hidden_records"][honest].update(injected=True),
            "fault called honest": lambda t: t["hidden_records"][fault].update(injected=False),
            "flag is a number": lambda t: t["hidden_records"][honest].update(injected=0),
            "edited record label": lambda t: t["reference"]["records"].update({honest: "contradictory"}),
            "edited law status": lambda t: t["reference"]["laws"]["L01"].update(status="unknown"),
            "missing claim": lambda t: t["reference"]["claims"].popitem(),
            "other allowance": lambda t: t["config"].update(inference_percent=50),
            "other families": lambda t: t["config"].update(families=["affine", "gated"]),
        }
        for name, edit in edits.items():
            with self.subTest(name):
                self.refused(edit)

    def test_noise_and_fault_sizes_are_bounded_even_if_everything_else_agrees(self):
        """Change the public value too, so that only the size of the offset is wrong."""
        for rid, offset in ((self.honest, 2), (self.fault, 3), (self.fault, 12)):
            packet, truth = copy.deepcopy(self.packet), copy.deepcopy(self.truth)
            row = next(r for r in packet["records"] if r["id"] == rid)
            row["value"] += offset - truth["hidden_records"][rid]["offset"]
            truth["hidden_records"][rid]["offset"] = offset
            from genesis.private.truth import _check_content

            with self.subTest(rid=rid, offset=offset), self.assertRaisesRegex(IntegrityError, rid):
                _check_content(packet, truth)

    def test_unreadable_truth(self):
        good = dumps(self.truth)
        for raw in (b"", b"{}", b"[]", b"null", good[:-5], good + b" ", b'{"seed":1,' + good[1:]):
            with self.subTest(raw=raw[:12]):
                with self.assertRaises(IntegrityError) as caught:
                    check_truth(self.raw, raw)
                # Refused by a check that foresaw it, not by the net beneath them all.
                self.assertNotRegex(str(caught.exception), r"^unexpected \w+:")

    def test_coherent_forgery_needs_the_commitment(self):
        """Swap in a different rule that fits as well, and fix every offset to match.

        Nothing inside the files can reveal this. Only a hash stored elsewhere can.
        """
        forged = copy.deepcopy(self.truth)
        swapped = False
        for law in self.packet["laws"]:
            law_id = law["id"]
            hidden = forged["hidden_laws"][law_id]
            rows = [r for r in self.packet["records"] if r["law"] == law_id]
            injected = frozenset(r["id"] for r in rows if forged["hidden_records"][r["id"]]["injected"])
            for (family, params), misses in version_space(law["arity"], rows).items():
                offsets = {r["id"]: r["value"] - predict(family, params, r["inputs"]) for r in rows}
                if misses == injected and all(4 <= abs(offsets[rid]) <= 11 for rid in injected):
                    rule = {"family": family, "params": list(params)}
                    if rule != hidden["rule"] and any(offsets[r["id"]] != forged["hidden_records"][r["id"]]["offset"] for r in rows):
                        hidden["rule"] = rule
                        for rid, offset in offsets.items():
                            forged["hidden_records"][rid]["offset"] = offset
                        swapped = True
                        break
            if swapped:
                break
        self.assertTrue(swapped, "dev seed 1 should offer an alternative rule")
        check_truth(self.raw, dumps(forged))
        with self.assertRaisesRegex(IntegrityError, "committed"):
            check_truth(self.raw, dumps(forged), sha256(dumps(self.truth)))

    def test_scores_state_whether_a_commitment_was_checked(self):
        silent = {"table": (dumps(empty_answer(self.packet)), b"", "ok")}
        raw = dumps(self.truth)
        self.assertEqual(score_all(self.raw, raw, silent)["truth_commitment"], "not supplied")
        self.assertEqual(score_all(self.raw, raw, silent, sha256(raw))["truth_commitment"], "matched")

    def test_scores_do_not_depend_on_system_order_or_name(self):
        silent = (dumps(empty_answer(self.packet)), b"", "ok")
        broken = (b"broken", b"", "ok")
        raw = dumps(self.truth)
        one = score_all(self.raw, raw, {"rhizome": silent, "table": broken})
        two = score_all(self.raw, raw, {"table": broken, "rhizome": silent})
        swapped = score_all(self.raw, raw, {"table": silent, "rhizome": broken})
        self.assertEqual(dumps(one), dumps(two))
        self.assertEqual(one["systems"]["rhizome"], swapped["systems"]["table"])


class RunManifest(Workspace):
    """What read_run accepts, beyond the audit's own examples."""

    def read(self, edit=lambda run: None, files=None):
        import tempfile
        from pathlib import Path

        folder = Path(tempfile.mkdtemp(dir=self.base))
        for name, answer in self.answers.items():
            (folder / f"{name}.json").write_bytes(answer)
            (folder / f"{name}.stderr").write_bytes(b"")
        run = copy.deepcopy(self.run)
        edit(run)
        (folder / "run.json").write_bytes(dumps(run))
        for name, content in (files or {}).items():
            if content is None:
                (folder / name).unlink()
            else:
                (folder / name).write_bytes(content)
        return read_run(folder, self.packet_bytes)

    def test_honest_run(self):
        run, answers = self.read()
        self.assertEqual(run, self.run)
        self.assertEqual({name: a[0] for name, a in answers.items()}, self.answers)

    def test_failed_systems_are_accepted_as_failures(self):
        for outcome, code in (("crashed", 1), ("killed", -9), ("killed", None), ("timeout", None), ("output_limit", None)):
            entry = {"outcome": outcome, "exit": code, "cpu_ms": None, "max_rss_kib": None}
            with self.subTest(outcome=outcome, exit=code):
                self.assertEqual(self.read(lambda run: run["systems"]["table"].update(entry))[1]["table"][2], outcome)

    def test_damage_is_refused(self):
        entry = lambda **change: lambda run: run["systems"]["graph"].update(change)  # noqa: E731
        edits = {
            "old schema": lambda run: run.update(schema="genesis.run/1"),
            "extra field": lambda run: run.update(note=1),
            "missing field": lambda run: run.pop("limits"),
            "other packet": lambda run: run.update(packet_sha256="0" * 64),
            # Every answer file is present here, so only the manifest check can object.
            "no systems": lambda run: run.update(systems={}),
            "one system missing": lambda run: run["systems"].pop("graph_degree"),
            "one system too many": lambda run: run["systems"].update(extra=run["systems"]["table"]),
            "systems is a list": lambda run: run.update(systems=[]),
            "entry is null": lambda run: run["systems"].update(graph=None),
            "entry without packet hash": lambda run: run["systems"]["graph"].pop("stdin_sha256"),
            "entry with extra field": entry(note=1),
            "error output changed": entry(stderr_sha256="0" * 64),
            "unknown outcome": entry(outcome="fine"),
            "outcome is a list": entry(outcome=[]),
            "exit is true": entry(exit=True),
            "crash with exit 0": entry(outcome="crashed"),
            "killed with exit 1": entry(outcome="killed", exit=1),
            "usage missing": entry(cpu_ms=None),
            "usage negative": entry(cpu_ms=-1),
            "memory above the limit": entry(max_rss_kib=10**7),
            "wall time above the limit": entry(wall_ms=10**7),
        }
        for name, edit in edits.items():
            with self.subTest(name):
                with self.assertRaises(IntegrityError) as caught:
                    self.read(edit)
                # Refused by a check that foresaw it, not by the net beneath them all.
                self.assertNotRegex(str(caught.exception), r"^unexpected \w+:")

    def test_files_must_match_the_manifest(self):
        good = dumps(self.run)
        duplicate = good.replace(b'"systems":{', b'"systems":{"table":' + dumps(self.run["systems"]["table"]) + b",", 1)
        self.assertRaises(Exception, loads, duplicate)
        cases = {
            "answer missing": {"graph.json": None},
            "error output missing": {"graph.stderr": None},
            "unexpected answer": {"extra.json": b"{}"},
            "system listed twice": {"run.json": duplicate},
            "manifest is not JSON": {"run.json": b"{"},
            "manifest missing": {"run.json": None},
        }
        for name, files in cases.items():
            with self.subTest(name):
                with self.assertRaises(IntegrityError) as caught:
                    self.read(files=files)
                # Refused by a check that foresaw it, not by the net beneath them all.
                self.assertNotRegex(str(caught.exception), r"^unexpected \w+:")


if __name__ == "__main__":
    unittest.main()
